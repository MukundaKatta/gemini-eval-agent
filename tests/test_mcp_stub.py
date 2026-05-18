from gemini_eval_agent.mcp_stub import (
    CANNED_PROJECTS,
    list_projects_response,
    list_traces_response,
    get_trace_detail_response,
    list_experiments_response,
    list_datasets_response,
    run_evaluation_response,
)


def test_canned_projects_loaded():
    assert len(CANNED_PROJECTS) >= 3
    names = [p.name for p in CANNED_PROJECTS]
    assert "checkout-rag-v2" in names


def test_list_projects_shape():
    payload = list_projects_response()
    assert "projects" in payload
    assert all("trace_count" in p for p in payload["projects"])


def test_list_traces_returns_requested_count():
    payload = list_traces_response("proj-checkout-rag", limit=10)
    assert payload["count"] == 10
    assert all(t["project"] == "proj-checkout-rag" for t in payload["traces"])


def test_get_trace_detail_has_spans_and_evals():
    detail = get_trace_detail_response("proj-checkout-rag-t-0003")
    assert "spans" in detail
    assert any(s["name"].startswith("vertex.gemini") for s in detail["spans"])
    assert any(e["name"] == "hallucination" for e in detail["evaluations"])


def test_list_experiments_has_winner():
    payload = list_experiments_response()
    assert all("winner" in e for e in payload["experiments"])


def test_list_datasets_has_row_counts():
    payload = list_datasets_response()
    assert all(d["row_count"] > 0 for d in payload["datasets"])


def test_run_evaluation_hallucination_passes_by_default():
    payload = run_evaluation_response("proj-checkout-rag", "hallucination")
    assert payload["evaluator"] == "hallucination"
    assert payload["verdict"] == "PASS"
    assert 0 <= payload["score"] <= 1


def test_run_evaluation_unknown_evaluator_defaults():
    payload = run_evaluation_response("proj-x", "made-up-eval")
    assert payload["evaluator"] == "made-up-eval"
    assert payload["score"] >= 0
