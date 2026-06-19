import re


class SMDItem:
    def __init__(self, name, property_desc):
        self.name = name
        self.property = property_desc

    def __repr__(self):
        return self.name


SMD_DATA = [
    ("RC0603FR-07100RL", "SMD резистор, 100 Ом, 1%, 0.1 Вт, корпус 0603"),
    ("RC0603FR-071KL", "SMD резистор, 1 кОм, 1%, 0.1 Вт, корпус 0603"),
    ("RC0603FR-074K7L", "SMD резистор, 4.7 кОм, 1%, 0.1 Вт, корпус 0603"),
    ("RC0603FR-0710KL", "SMD резистор, 10 кОм, 1%, 0.1 Вт, корпус 0603"),
    ("RC0603JR-0722KL", "SMD резистор, 22 кОм, 5%, 0.1 Вт, корпус 0603"),
    ("RC0805FR-07100RL", "SMD резистор, 100 Ом, 1%, 0.125 Вт, корпус 0805"),
    ("RC0805FR-071KL", "SMD резистор, 1 кОм, 1%, 0.125 Вт, корпус 0805"),
    ("RC0805FR-074K7L", "SMD резистор, 4.7 кОм, 1%, 0.125 Вт, корпус 0805"),
    ("RC0805FR-0710KL", "SMD резистор, 10 кОм, 1%, 0.125 Вт, корпус 0805"),
    ("RC0805JR-07100KL", "SMD резистор, 100 кОм, 5%, 0.125 Вт, корпус 0805"),
    ("RC1206FR-0710RL", "SMD резистор, 10 Ом, 1%, 0.25 Вт, корпус 1206"),
    ("RC1206FR-07220RL", "SMD резистор, 220 Ом, 1%, 0.25 Вт, корпус 1206"),
    ("RC1206FR-0710KL", "SMD резистор, 10 кОм, 1%, 0.25 Вт, корпус 1206"),
    ("RC1206JR-071ML", "SMD резистор, 1 МОм, 5%, 0.25 Вт, корпус 1206"),
    ("CRCW2512R100FKEG", "SMD резистор, 0.1 Ом, 1%, 1 Вт, корпус 2512"),
    ("CRCW25121K00FKEG", "SMD резистор, 1 кОм, 1%, 1 Вт, корпус 2512"),
    ("CRCW251210K0FKEG", "SMD резистор, 10 кОм, 1%, 1 Вт, корпус 2512"),
    ("CRCW2512100KFKEG", "SMD резистор, 100 кОм, 1%, 1 Вт, корпус 2512"),
]


def levenshtein_distance(first, second):
    if len(first) < len(second):
        return levenshtein_distance(second, first)

    if len(second) == 0:
        return len(first)

    previous_row = list(range(len(second) + 1))

    for i, first_char in enumerate(first):
        current_row = [i + 1]

        for j, second_char in enumerate(second):
            insert_cost = previous_row[j + 1] + 1
            delete_cost = current_row[j] + 1
            replace_cost = previous_row[j] + (first_char != second_char)

            current_row.append(
                min(insert_cost, delete_cost, replace_cost)
            )

        previous_row = current_row

    return previous_row[-1]


def similarity(first, second):
    max_length = max(len(first), len(second))

    if max_length == 0:
        return 1.0

    distance = levenshtein_distance(first, second)
    return 1 - distance / max_length


def fuzzy_search_original(
    query,
    items,
    threshold=0.0,
    search_fields=None,
    field_weights=None
):
    if search_fields is None:
        search_fields = ["name", "property"]

    if field_weights is None:
        field_weights = {
            "name": 0.5,
            "property": 0.5
        }

    results = []

    for item in items:
        score_sum = 0.0
        weight_sum = 0.0

        for field in search_fields:
            text = getattr(item, field)
            weight = field_weights.get(field, 1.0)

            score_sum += similarity(query, text) * weight
            weight_sum += weight

        if weight_sum == 0:
            final_score = 0.0
        else:
            final_score = score_sum / weight_sum

        if final_score >= threshold:
            results.append((item, final_score))

    results.sort(key=lambda result: result[1], reverse=True)

    return results


def normalize(text):
    text = text.lower().strip()
    text = text.replace("ё", "е")

    text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    text = text.replace(",", " ")

    text = re.sub(
        r"(\d+)[кk](\d+)",
        r"\1.\2 kohm",
        text
    )

    text = re.sub(
        r"(\d+)[rр](\d+)",
        r"\1.\2 ohm",
        text
    )

    text = re.sub(
        r"(\d+(?:\.\d+)?)\s*[кk](?=\s|$)",
        r"\1 kohm",
        text
    )

    text = re.sub(
        r"(\d+(?:\.\d+)?)\s*[rр](?=\s|$)",
        r"\1 ohm",
        text
    )

    replacements = {
        "килоом": "kohm",
        "к ом": "kohm",
        "ком": "kohm",
        "kohms": "kohm",
        "мегаом": "mohm",
        "м ом": "mohm",
        "мом": "mohm",
        "megohm": "mohm",
        "ohms": "ohm",
        "ом": "ohm",
        "ватт": "w",
        "вт": "w",
    }

    for old_value, new_value in replacements.items():
        text = text.replace(old_value, new_value)

    text = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", text)
    text = re.sub(r"[^a-zа-я0-9.%]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    text = re.sub(
        r"(\d+(?:\.\d+)?)\s+(kohm|mohm|ohm|w)\b",
        r"\1\2",
        text
    )

    return text


def parameter_type(word):
    if word.endswith(("kohm", "mohm", "ohm")):
        return "resistance"

    if word.endswith("w") and any(char.isdigit() for char in word):
        return "power"

    if word.endswith("%"):
        return "tolerance"

    return "other"


def token_similarity(query, text):
    query = normalize(query)
    text = normalize(text)

    if not query or not text:
        return 0.0

    if query == text:
        return 1.0

    compact_query = query.replace(" ", "")
    compact_text = text.replace(" ", "")

    if compact_query == compact_text:
        return 1.0

    query_words = query.split()
    text_words = text.split()

    word_scores = []
    word_weights = []

    for query_word in query_words:
        best_score = 0.0
        query_type = parameter_type(query_word)

        for text_word in text_words:
            text_type = parameter_type(text_word)

            if query_type != "other" and query_type != text_type:
                continue

            current_score = similarity(query_word, text_word)

            if query_type != "other" and query_word != text_word:
                current_score *= 0.25

            if current_score > best_score:
                best_score = current_score

        word_scores.append(best_score)

        if query_type == "resistance":
            word_weights.append(2.5)
        elif query_type == "power":
            word_weights.append(1.5)
        else:
            word_weights.append(1.0)

    score_sum = 0.0
    weight_sum = 0.0

    for score, weight in zip(word_scores, word_weights):
        score_sum += score * weight
        weight_sum += weight

    token_score = score_sum / weight_sum
    full_score = similarity(query, text)

    substring_score = 0.0
    compact_score = 0.0

    if query in text:
        substring_score = 0.95

    if compact_query in compact_text:
        compact_score = 0.95

    return max(
        token_score,
        full_score,
        substring_score,
        compact_score
    )


def fuzzy_search(
    query,
    items,
    threshold=0.55,
    search_fields=None,
    field_weights=None,
    limit=None
):
    if not normalize(query):
        return []

    if search_fields is None:
        search_fields = ["name", "property"]

    if field_weights is None:
        field_weights = {
            "name": 0.35,
            "property": 0.65
        }

    results = []

    for item in items:
        score_sum = 0.0
        weight_sum = 0.0
        best_field_score = 0.0

        for field in search_fields:
            weight = field_weights.get(field, 1.0)

            if weight <= 0:
                continue

            field_score = token_similarity(
                query,
                getattr(item, field)
            )

            score_sum += field_score * weight
            weight_sum += weight
            best_field_score = max(
                best_field_score,
                field_score
            )

        if weight_sum == 0:
            continue

        weighted_score = score_sum / weight_sum

        final_score = max(
            weighted_score,
            best_field_score * 0.9
        )

        if final_score >= threshold:
            results.append((item, final_score))

    results.sort(
        key=lambda result: result[1],
        reverse=True
    )

    if limit is not None:
        return results[:limit]

    return results


def print_results(results):
    if not results:
        print("Ничего не найдено")
        return

    for item, score in results:
        print(f"{item.name}, рейтинг: {score:.3f}")
        print(item.property)


def main():
    items = [
        SMDItem(name, property_desc)
        for name, property_desc in SMD_DATA
    ]

    test_queries = [
        "10 кОм 1% 0805",
        "rc0805fr0710kl",
        "4к7 0603",
        "100 Ом 5% 0805",
        "0,1 Ом 1 Вт 2512",
        "22 ком 5% 0603",
        "несуществующая модель 777 кОм",
    ]

    for query in test_queries:
        print("Запрос:", query)

        old_results = fuzzy_search_original(
            query,
            items,
            threshold=0.2
        )[:3]

        print("До исправления:")
        print_results(old_results)

        new_results = fuzzy_search(
            query,
            items,
            threshold=0.55,
            limit=3
        )

        print("После исправления:")
        print_results(new_results)
        print()


if __name__ == "__main__":
    main()
