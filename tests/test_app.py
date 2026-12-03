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
