"""
tests/test_app.py — Flask route smoke tests.
"""
import importlib

import pytest


@pytest.fixture
def flask_app():
    mod = importlib.import_module("app.main")
    mod.app.config["TESTING"] = True
    return mod.app


@pytest.fixture
def client(flask_app):
    return flask_app.test_client()


class TestFlaskRoutes:
    def test_health_returns_ok(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.get_json() == {"status": "ok"}

    def test_index_returns_html(self, client):
        resp = client.get("/")
        assert resp.status_code == 200
        assert b"html" in resp.data.lower() or resp.mimetype == "text/html"


# --- v2 per-clause endpoint -------------------------------------------------

NONCOMPETE = "The Service Provider shall not engage in any competing business for two years after termination."


@pytest.fixture
def v2_client(flask_app, monkeypatch):
    mod = importlib.import_module("app.main")
    # skip the embedding classifier (slow model load); retrieval and generation stay real
    monkeypatch.setattr(mod, "classify_clauses",
                        lambda clauses, use_embeddings=True: [dict(clauses[0], clause_type="NonCompete")])
    return flask_app.test_client()


def test_v2_clause_rejects_empty_and_oversized(v2_client):
    assert v2_client.post("/v2/clause", json={"clause_text": "  "}).status_code == 400
    assert v2_client.post("/v2/clause", json={"clause_text": "x" * 9000}).status_code == 400


def test_v2_clause_answer_cites_only_retrieved_sections(v2_client, monkeypatch):
    monkeypatch.setenv("LCA_LLM_BACKEND", "fake")
    j = v2_client.post("/v2/clause", json={"clause_text": NONCOMPETE}).get_json()
    assert j["status"] == "answered" and j["refused_by"] is None and j["clause_type"] == "NonCompete"
    retrieved = {s["section_id"] for s in j["sections"]}
    assert "ICA_S27" in retrieved
    assert {c for r in j["risks"] for c in r["citations"]} <= retrieved
    assert j["checks"]["citations_unsupported"] == 0


def test_v2_clause_reports_unreachable_llm_as_refusal(v2_client, monkeypatch):
    monkeypatch.setenv("LCA_LLM_BACKEND", "ollama")
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:9")   # nothing listens here
    j = v2_client.post("/v2/clause", json={"clause_text": NONCOMPETE}).get_json()
    assert j["status"] == "refused" and j["refused_by"] == "LLM unavailable"


def test_report_has_v2_button_and_script():
    from pipeline.generator import generate_report
    html = generate_report([{"clause_id": "c1", "clause_text": NONCOMPETE, "clause_type": "NonCompete",
                             "risk_level": "HIGH", "retrieved_sections": []}])
    assert 'class="v2-btn"' in html and "/v2/clause" in html and "innerHTML" not in html


# --- JSON API for the three-pane UI ------------------------------------------

def test_api_demo_returns_all_clauses_with_positions(client, monkeypatch):
    import pipeline.pipeline as pp
    monkeypatch.setattr(pp, "classify_clauses",
                        lambda cl, use_embeddings=True: [dict(x, clause_type="Termination", risk_level="MEDIUM") for x in cl])
    j = client.get("/api/demo").get_json()
    assert len(j["clauses"]) == 12                       # incl. the short 8.1, 9.1, 9.2 clauses
    for cl in j["clauses"]:
        assert j["text"][cl["start"]:cl["end"]].strip().startswith(cl["clause_text"][:12])
    assert j["insights"]["total"] == 12 and "disclaimer" in j


def test_api_analyse_rejects_missing_and_wrong_type(client):
    import io
    assert client.post("/api/analyse").status_code == 400
    resp = client.post("/api/analyse", data={"contract": (io.BytesIO(b"x"), "a.docx")})
    assert resp.status_code == 400 and "PDF" in resp.get_json()["error"]


def test_v2_script_served(client):
    resp = client.get("/v2.js")
    assert resp.status_code == 200 and resp.mimetype == "application/javascript" and b"/v2/clause" in resp.data


# --- review fixes on PR #7 --------------------------------------------------

def test_v2_clause_rejects_clauses_the_prompt_would_cut(v2_client, monkeypatch):
    from pipeline.llm_generator import MAX_CLAUSE_CHARS
    monkeypatch.setenv("LCA_LLM_BACKEND", "fake")
    too_long = v2_client.post("/v2/clause", json={"clause_text": "x" * (MAX_CLAUSE_CHARS + 1)})
    assert too_long.status_code == 400
    # at the limit (surrounding whitespace is stripped before the prompt, so it doesn't count)
    at_limit = v2_client.post("/v2/clause", json={"clause_text": "  " + "x" * MAX_CLAUSE_CHARS + "\n"})
    assert at_limit.status_code == 200


def test_v2_off_in_public_mode_without_backend(v2_client, monkeypatch):
    mod = importlib.import_module("app.main")
    monkeypatch.setattr(mod, "PUBLIC", True)
    monkeypatch.delenv("LCA_LLM_BACKEND", raising=False)
    resp = v2_client.post("/v2/clause", json={"clause_text": NONCOMPETE})
    assert resp.status_code == 503 and "LCA_LLM_BACKEND" in resp.get_json()["error"]
    page = v2_client.get("/").get_data(as_text=True)
    assert "var V2_ENABLED = false;" in page and "Run the verified LLM" not in page


def test_v2_on_in_public_mode_with_backend(v2_client, monkeypatch):
    mod = importlib.import_module("app.main")
    monkeypatch.setattr(mod, "PUBLIC", True)
    monkeypatch.setenv("LCA_LLM_BACKEND", "fake")
    assert v2_client.post("/v2/clause", json={"clause_text": NONCOMPETE}).get_json()["status"] == "answered"
    assert "var V2_ENABLED = true;" in v2_client.get("/").get_data(as_text=True)


def test_v2_on_locally_by_default(client, monkeypatch):
    mod = importlib.import_module("app.main")
    monkeypatch.setattr(mod, "PUBLIC", False)
    monkeypatch.delenv("LCA_LLM_BACKEND", raising=False)
    assert mod._v2_backend() == "ollama"
    assert "var V2_ENABLED = true;" in client.get("/").get_data(as_text=True)


def test_async_report_served_per_task_in_public_mode(client, monkeypatch):
    import io
    import time
    mod = importlib.import_module("app.main")
    monkeypatch.setattr(mod, "PUBLIC", True)
    monkeypatch.setattr(mod, "ARTIFACT_DIR", None)
    seen = {}

    def fake_run_pipeline(**kw):
        seen["artifact_dir"] = kw["artifact_dir"]
        return "<html>report for this visitor</html>", [{"clause_id": "1"}]

    monkeypatch.setattr(mod, "run_pipeline", fake_run_pipeline)
    resp = client.post("/analyse/async", data={"contract": (io.BytesIO(b"1.1 Terms."), "c.txt")},
                       content_type="multipart/form-data")
    task_id = resp.get_json()["task_id"]
    for _ in range(200):
        status = client.get(f"/status/{task_id}").get_json()
        if status["status"] != "running":
            break
        time.sleep(0.02)
    assert status["status"] == "done" and seen["artifact_dir"] is None
    assert status["report_url"] == f"/report/{task_id}"
    assert "/export/json" not in status["message"]
    report = client.get(status["report_url"])
    assert report.status_code == 200 and b"report for this visitor" in report.data


def test_task_report_unknown_or_unfinished_is_404(client):
    mod = importlib.import_module("app.main")
    assert client.get("/report/no-such-task").status_code == 404
    mod._TASKS["still-running"] = {"status": "running"}
    try:
        assert client.get("/report/still-running").status_code == 404
    finally:
        mod._TASKS.pop("still-running", None)
