def hit_rate_at_k(retrieved_ids: list[list[str]], relevant_ids: list[set[str]], k: int = 5) -> float:
    """Share of queries with at least one relevant document in top-k."""
    if not retrieved_ids:
        return 0.0
    hits = sum(
        bool(set(retrieved[:k]) & relevant)
        for retrieved, relevant in zip(retrieved_ids, relevant_ids)
    )
    return hits / len(retrieved_ids)

def prompt_comparison(outputs: dict[str, list[str]]) -> dict:
    """Basic measurable check; semantic correctness still needs evaluation."""
    result = {}
    for version, answers in outputs.items():
        result[version] = {
            "sample_count": len(answers),
            "non_empty_rate": (
                sum(bool(answer.strip()) for answer in answers) / len(answers)
                if answers else 0.0
            ),
        }
    return result


def _tokens(text: str) -> set[str]:
    return {token for token in text.lower().split() if token}


def lexical_overlap(answer: str, reference: str) -> float | None:
    if not reference.strip():
        return None
    answer_tokens = _tokens(answer)
    reference_tokens = _tokens(reference)
    if not answer_tokens or not reference_tokens:
        return 0.0
    return len(answer_tokens & reference_tokens) / len(answer_tokens | reference_tokens)


def compare_prompt_outputs(
    answer_a: str,
    answer_b: str,
    context: str,
    gold_answer: str,
    retrieved_ids: list[str],
    relevant_ids: list[str],
) -> dict:
    metrics = {
        "a": prompt_comparison({"a": [answer_a]})["a"],
        "b": prompt_comparison({"b": [answer_b]})["b"],
        "faithfulness": {
            "a": lexical_overlap(answer_a, context),
            "b": lexical_overlap(answer_b, context),
            "note": "Лексическое пересечение с контекстом. Это не LLM-as-judge.",
        },
        "answer_correctness": None,
        "retrieval_hit_rate_at_5": None,
    }
    if gold_answer.strip():
        metrics["answer_correctness"] = {
            "a": lexical_overlap(answer_a, gold_answer),
            "b": lexical_overlap(answer_b, gold_answer),
        }
    if relevant_ids:
        metrics["retrieval_hit_rate_at_5"] = hit_rate_at_k(
            [retrieved_ids],
            [set(relevant_ids)],
            k=5,
        )
    return metrics

def recall_at_k(
    retrieved_ids: list[list[str]],
    relevant_ids: list[set[str]],
    k: int = 5,
) -> float:
    """Average recall of relevant documents in top-k results."""
    if not retrieved_ids:
        return 0.0

    scores = []

    for retrieved, relevant in zip(retrieved_ids, relevant_ids):
        if not relevant:
            continue

        found = set(retrieved[:k]) & relevant
        scores.append(len(found) / len(relevant))

    return sum(scores) / len(scores) if scores else 0.0


def mean_reciprocal_rank(
    retrieved_ids: list[list[str]],
    relevant_ids: list[set[str]],
) -> float:
    """Mean reciprocal rank of the first relevant document."""
    if not retrieved_ids:
        return 0.0

    reciprocal_ranks = []

    for retrieved, relevant in zip(retrieved_ids, relevant_ids):
        rank = next(
            (
                index
                for index, document_id in enumerate(retrieved, start=1)
                if document_id in relevant
            ),
            None,
        )

        reciprocal_ranks.append(1 / rank if rank else 0.0)

    return sum(reciprocal_ranks) / len(reciprocal_ranks)
