"""tests/test_insights.py — side-panel insights for the web UI."""
from pipeline.insights import build_insights, clause_view, risk_score


def c(ctype, risk, cid="x"):
    return {"clause_id": cid, "clause_type": ctype, "risk_level": risk, "clause_text": "t", "retrieved_sections": []}


def test_score_is_weighted_share_of_risk():
    assert risk_score([]) == 0
    assert risk_score([c("NonCompete", "HIGH")] * 3) == 100
    assert risk_score([c("PaymentTerms", "LOW")] * 3) == 0
    assert risk_score([c("A", "HIGH"), c("B", "MEDIUM"), c("C", "LOW")]) == 44   # (3+1+0)/9


def test_top_issues_high_first_then_medium_in_document_order():
    clauses = [c("Termination", "MEDIUM", "c0"), c("NonCompete", "HIGH", "c1"),
               c("PaymentTerms", "LOW", "c2"), c("Indemnification", "HIGH", "c3")]
    ins = build_insights(clauses)
    assert [t["clause_id"] for t in ins["top_issues"]] == ["c1", "c3", "c0"]
    assert ins["counts"] == {"HIGH": 2, "MEDIUM": 1, "LOW": 1}
    assert ins["score"] == 58 and ins["level"] == "Medium"            # (3+3+1+0)/12, High starts at 60


def test_missing_standard_clauses_and_dispute_resolution_by_either_type():
    present = ["Termination", "GoverningLaw", "Jurisdiction", "Confidentiality",
               "LiabilityCap", "Indemnification", "ForceMajeure"]
    ins = build_insights([c(t, "MEDIUM") for t in present])
    assert [m["label"] for m in ins["missing"]] == ["Payment terms"]


def test_clause_view_has_plain_text_explanation():
    v = clause_view({"clause_id": "c1", "clause_type": "NonCompete", "risk_level": "HIGH", "clause_text": "t",
                     "char_start": 3, "char_end": 9,
                     "retrieved_sections": [{"section_id": "ICA_S27", "title": "Restraint", "source": "statute_map"}]})
    assert "<" not in v["explanation"] and "Section 27" in v["explanation"]
    assert (v["start"], v["end"]) == (3, 9) and v["sections"][0]["source"] == "statute_map"
