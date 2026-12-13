from app.services.evaluation import compare_prompt_outputs, hit_rate_at_k, lexical_overlap
from app.services.llm import LLMRouter
from app.services.retrieval import HybridRetriever


def test_hit_rate_at_k():
    retrieved = [["a", "b", "c"], ["x", "y"]]
    relevant = [{"c"}, {"z"}]
    assert hit_rate_at_k(retrieved, relevant, k=5) == 0.5


def test_lexical_overlap_none_without_gold():
    assert lexical_overlap("ответ", "") is None


def test_compare_metrics_without_gold():
    metrics = compare_prompt_outputs(
        "Возврат за 14 дней",
        "Нет данных",
        "Возврат денежных средств можно запросить в течение 14 календарных дней",
        "",
        ["faq-1"],
        [],
    )
    assert metrics["answer_correctness"] is None
    assert metrics["retrieval_hit_rate_at_5"] is None
    assert metrics["faithfulness"]["a"] is not None


def test_compare_metrics_with_gold_and_hit_rate():
    metrics = compare_prompt_outputs(
        "14 дней",
        "месяц",
        "возврат 14 дней",
        "14 дней",
        ["faq-1", "faq-2"],
        ["faq-1"],
    )
    assert metrics["answer_correctness"]["a"] > metrics["answer_correctness"]["b"]
    assert metrics["retrieval_hit_rate_at_5"] == 1.0


def test_router_complex_question():
    decision = LLMRouter().route("Подробно проанализируй, почему возврат занимает так много времени")
    assert decision.query_type == "complex"


def test_router_simple_question():
    decision = LLMRouter().route("Как оформить возврат?")
    assert decision.query_type == "simple"


def test_rrf_prefers_shared_documents():
    semantic = [
        {"document_id": "1", "source": "a", "text": "one", "score": 0.9},
        {"document_id": "2", "source": "b", "text": "two", "score": 0.8},
    ]
    keyword = [
        {"document_id": "2", "source": "b", "text": "two", "score": 4.0},
        {"document_id": "3", "source": "c", "text": "three", "score": 1.0},
    ]
    fused = HybridRetriever.reciprocal_rank_fusion(semantic, keyword)
    assert fused[0]["document_id"] == "2"
