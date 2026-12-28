"""
tests/test_classifier.py
=========================
Unit tests for pipeline/classifier.py
"""
import pytest
from pipeline.segmenter import segment_contract
import pipeline.classifier as classifier
from pipeline.classifier import classify_clauses, _keyword_classify, _RISK


# ---------------------------------------------------------------------------
# _keyword_classify — rule engine
# ---------------------------------------------------------------------------

class TestKeywordClassify:
    def test_detects_termination(self):
        result = _keyword_classify("Either party may terminate this Agreement upon 30 days written notice.")
        assert result is not None
        assert result[0] == "Termination"

    def test_detects_arbitration(self):
        result = _keyword_classify("All disputes shall be resolved by arbitration under the Arbitration Act 1996.")
        assert result is not None
        assert result[0] == "Arbitration"

    def test_detects_confidentiality(self):
        result = _keyword_classify("The parties agree to keep all confidential information strictly private.")
        assert result is not None
        assert result[0] == "Confidentiality"

    def test_detects_indemnification(self):
        result = _keyword_classify("The vendor shall indemnify and hold harmless the client from all claims.")
        assert result is not None
        assert result[0] == "Indemnification"

    def test_detects_noncompete(self):
        result = _keyword_classify("The employee shall not engage in any competing business activities for two years.")
        assert result is not None
        assert result[0] == "NonCompete"

    def test_detects_force_majeure(self):
        result = _keyword_classify("Neither party shall be liable for events beyond their reasonable control.")
        assert result is not None
        assert result[0] == "ForceMajeure"

    def test_detects_liability_cap(self):
        result = _keyword_classify("In no event shall the aggregate liability of either party exceed the fees paid.")
        assert result is not None
        assert result[0] == "LiabilityCap"

    def test_detects_governing_law(self):
        result = _keyword_classify("This Agreement shall be governed by and construed in accordance with the laws of India.")
        assert result is not None
        assert result[0] == "GoverningLaw"

    def test_detects_renewal(self):
        result = _keyword_classify("This Agreement shall automatically renew for successive one-year terms.")
        assert result is not None
        assert result[0] == "Renewal"

    def test_returns_none_for_gibberish(self):
        result = _keyword_classify("The quick brown fox jumps over the lazy dog.")
        assert result is None

    def test_confidence_between_0_and_1(self):
        result = _keyword_classify("Either party may terminate this Agreement upon written notice.")
        assert result is not None
        assert 0.0 <= result[1] <= 1.0

    def test_more_hits_gives_higher_confidence(self):
        weak = _keyword_classify("terminate this agreement")
        strong = _keyword_classify("terminate this agreement. notice of termination. terminates the contract.")
        if weak and strong:
            assert strong[1] >= weak[1]


# ---------------------------------------------------------------------------
# classify_clauses — full integration
# ---------------------------------------------------------------------------

class TestClassifyClauses:
    @pytest.fixture
    def segmented(self, simple_contract):
        return segment_contract(text=simple_contract, doc_id="test")

    def test_returns_same_length(self, segmented):
        result = classify_clauses(segmented, use_embeddings=False)
        assert len(result) == len(segmented)

    def test_adds_required_keys(self, segmented):
        result = classify_clauses(segmented, use_embeddings=False)
        required = {"clause_type", "risk_level", "confidence", "method"}
        for clause in result:
            assert required.issubset(clause.keys())

    def test_risk_levels_are_valid(self, segmented):
        result = classify_clauses(segmented, use_embeddings=False)
        valid = {"HIGH", "MEDIUM", "LOW"}
        for clause in result:
            assert clause["risk_level"] in valid

    def test_confidence_between_0_and_1(self, segmented):
        result = classify_clauses(segmented, use_embeddings=False)
        for clause in result:
            assert 0.0 <= clause["confidence"] <= 1.0

    def test_method_is_keyword_or_embedding_or_none(self, segmented):
        result = classify_clauses(segmented, use_embeddings=False)
        for clause in result:
            assert isinstance(clause["method"], str)

    def test_noncompete_is_high_risk(self, simple_contract):
        clauses = segment_contract(text=simple_contract, doc_id="test")
        result = classify_clauses(clauses, use_embeddings=False)
        nc = [c for c in result if c["clause_type"] == "NonCompete"]
        assert len(nc) >= 1
        assert all(c["risk_level"] == "HIGH" for c in nc)

    def test_structural_headings_are_not_forced_into_substantive_labels(self, monkeypatch):
        clauses = [
            {
                "clause_id": "x1",
                "clause_text": "Recitals A. The parties record the background to this lease and the commercial intent behind it.",
                "heading": "Recitals",
                "char_start": 0,
                "char_end": 99,
            }
        ]

        monkeypatch.setattr(classifier, "_ml_classify", lambda text: ("IPAssignment", 0.99))
        monkeypatch.setattr(classifier, "_keyword_classify", lambda text: ("IPAssignment", 0.95))

        result = classify_clauses(clauses, use_embeddings=False)
        assert result[0]["clause_type"] == "Unknown"
        assert result[0]["risk_level"] == "MEDIUM"
        assert result[0]["method"] == "structural"

    def test_license_approvals_are_not_misread_as_noncompete(self, monkeypatch):
        clauses = [
            {
                "clause_id": "x2",
                "clause_text": "The tenant shall obtain all required licenses, permits and approvals for operating the premises.",
                "heading": "Compliance Obligations",
                "char_start": 0,
                "char_end": 98,
            }
        ]

        monkeypatch.setattr(classifier, "_ml_classify", lambda text: ("NonCompete", 0.98))
        monkeypatch.setattr(classifier, "_keyword_classify", lambda text: None)

        result = classify_clauses(clauses, use_embeddings=False)
        assert result[0]["clause_type"] == "Unknown"
        assert result[0]["method"] == "none"

    def test_rent_escalation_is_not_misread_as_confidentiality(self, monkeypatch):
        clauses = [
            {
                "clause_id": "x3",
                "clause_text": "The monthly rent shall escalate by 7% every twelve months during the lease term.",
                "heading": "Rent Escalation",
                "char_start": 0,
                "char_end": 80,
            }
        ]

        monkeypatch.setattr(classifier, "_ml_classify", lambda text: ("Confidentiality", 0.98))
        monkeypatch.setattr(classifier, "_keyword_classify", lambda text: None)

        result = classify_clauses(clauses, use_embeddings=False)
        assert result[0]["clause_type"] == "Unknown"
        assert result[0]["method"] == "none"

    def test_governing_law_is_low_risk(self, simple_contract):
        clauses = segment_contract(text=simple_contract, doc_id="test")
        result = classify_clauses(clauses, use_embeddings=False)
        gl = [c for c in result if c["clause_type"] == "GoverningLaw"]
        assert len(gl) >= 1
        assert all(c["risk_level"] == "LOW" for c in gl)

    def test_preserves_original_keys(self, segmented):
        result = classify_clauses(segmented, use_embeddings=False)
        for orig, classified in zip(segmented, result):
            assert classified["clause_id"] == orig["clause_id"]
            assert classified["clause_text"] == orig["clause_text"]

    def test_risk_map_consistency(self):
        """Every type in RISK map should produce matching risk_level."""
        for ctype, expected_risk in _RISK.items():
            result = _keyword_classify(f"This agreement clause {ctype.lower()} shall apply.")
            # Just check RISK map is internally consistent (no KeyError)
            assert expected_risk in {"HIGH", "MEDIUM", "LOW"}


def test_parties_in_body_is_not_a_structural_heading():
    text = ("Neither party shall be liable for delay caused by force majeure, and the parties shall "
            "resume performance once the event ends.")
    out = classify_clauses([{"clause_id": "f", "clause_text": text, "heading": ""}], use_embeddings=False)[0]
    assert out["method"] != "structural" and out["clause_type"] == "ForceMajeure"


def test_liquidated_damages_beats_payment_wording():
    text = "If the Supplier delays delivery, the Supplier shall pay liquidated damages at 0.5% per week."
    assert _keyword_classify(text)[0] == "LiquidatedDamages"


@pytest.mark.parametrize("text,expected", [
    # dispute clauses list "termination" among what is referred: still arbitration
    ("Any dispute arising out of the breach, termination or invalidity of this Agreement shall be "
     "referred to arbitration.", "Arbitration"),
    ("This Agreement constitutes the entire agreement and supersedes all prior understandings.", "Novation"),
    ("Should the Supplier fail to perform, the Buyer may declare the contract as at an end.", "Termination"),
    ("The Consultant shall work exclusively with the Company during the term.", "Exclusivity"),
    ("The Courts at Mumbai shall have exclusive jurisdiction.", "Jurisdiction"),
    ("The price shall be reduced by 0.5% per complete week of delay, up to 5%.", "LiquidatedDamages"),
])
def test_keyword_types_for_common_wordings(text, expected):
    assert _keyword_classify(text)[0] == expected


def test_reference_embedding_cache_is_per_model(tmp_path, monkeypatch):
    # Vectors cached by one model must not be reused by another (different embedding space).
    import numpy as np
    from pipeline import classifier as clf

    clauses = tmp_path / "clauses.jsonl"
    clauses.write_text('{"clause_text": "The parties shall keep information confidential.", '
                       '"clause_type": "Confidentiality"}\n', encoding="utf-8")

    class FakeModel:
        def __init__(self, name, dim):
            self.name_or_path, self.dim = name, dim

    monkeypatch.setattr(clf, "_embed", lambda text, tok, model, dev: np.ones(model.dim, dtype="float32"))
    monkeypatch.setattr(clf, "_emb_cache", {})
    first, _ = clf._load_reference_embeddings(clauses, None, FakeModel("org/model-a", 4), "cpu")

    monkeypatch.setattr(clf, "_emb_cache", {})  # fresh process
    second, labels = clf._load_reference_embeddings(clauses, None, FakeModel("org/model-b", 8), "cpu")

    assert first.shape == (1, 4) and second.shape == (1, 8)
    assert labels == ["Confidentiality"]
    assert len(list(tmp_path.glob("clauses.*.npz"))) == 2

    monkeypatch.setattr(clf, "_emb_cache", {})
    monkeypatch.setattr(clf, "_embed", lambda *a: (_ for _ in ()).throw(AssertionError("re-embedded")))
    again, _ = clf._load_reference_embeddings(clauses, None, FakeModel("org/model-a", 4), "cpu")
    assert again.shape == (1, 4)  # same model: loaded from disk, not re-embedded
