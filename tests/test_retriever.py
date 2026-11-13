"""
tests/test_retriever.py
=======================
Unit tests for pipeline/retriever.py
"""
import pytest
from pathlib import Path
from pipeline.retriever import (
    _load_registry,
    _build_bm25,
    _tokenise,
    _rrf_merge,
    _STATUTE_MAP,
    load_kb_artifacts,
    retrieve_statutes,
)

ROOT = Path(__file__).resolve().parents[1]
KB_DIR = ROOT / "knowledge_base"


# ---------------------------------------------------------------------------
# _tokenise
# ---------------------------------------------------------------------------

class TestTokenise:
    def test_lowercases(self):
        assert _tokenise("Hello World") == ["hello", "world"]

    def test_strips_punctuation(self):
        assert _tokenise("clause, (section).") == ["clause", "section"]

    def test_empty_string(self):
        assert _tokenise("") == []

    def test_numbers_excluded(self):
        tokens = _tokenise("section 27 agreement")
        assert "27" not in tokens


# ---------------------------------------------------------------------------
# _rrf_merge
# ---------------------------------------------------------------------------

class TestRrfMerge:
    def test_returns_sorted_by_score(self):
        lists = [["A", "B", "C"], ["A", "C", "D"]]
        result = _rrf_merge(lists)
        scores = [s for _, s in result]
        assert scores == sorted(scores, reverse=True)

    def test_item_in_multiple_lists_ranks_higher(self):
        lists = [["A", "B"], ["A", "C"]]
        result = _rrf_merge(lists)
        top_id = result[0][0]
        assert top_id == "A"

    def test_empty_lists(self):
        assert _rrf_merge([]) == []

    def test_single_list(self):
        result = _rrf_merge([["X", "Y", "Z"]])
        ids = [i for i, _ in result]
        assert ids == ["X", "Y", "Z"]

    def test_scores_are_positive(self):
        result = _rrf_merge([["A", "B"], ["B", "C"]])
        assert all(s > 0 for _, s in result)

    def test_deduplicates(self):
        lists = [["A", "A", "B"], ["A"]]
        result = _rrf_merge(lists)
        ids = [i for i, _ in result]
        assert len(ids) == len(set(ids))


# ---------------------------------------------------------------------------
# _load_registry
# ---------------------------------------------------------------------------

class TestLoadRegistry:
    def test_loads_dict(self):
        reg = _load_registry(KB_DIR)
        assert isinstance(reg, dict)

    def test_has_ica_sections(self):
        reg = _load_registry(KB_DIR)
        assert len(reg) > 0
        assert any(k.startswith("ICA_S") for k in reg)

    def test_section_has_required_keys(self):
        reg = _load_registry(KB_DIR)
        sample = next(iter(reg.values()))
        assert "id" in sample
        assert "text" in sample
        assert "title" in sample

    def test_key_statute_sections_present(self):
        reg = _load_registry(KB_DIR)
        critical = ["ICA_S27", "ICA_S56", "ICA_S73", "ICA_S124"]
        for sid in critical:
            assert sid in reg, f"{sid} missing from knowledge base"


# ---------------------------------------------------------------------------
# _build_bm25
# ---------------------------------------------------------------------------

class TestBuildBm25:
    @pytest.fixture
    def bm25(self):
        reg = _load_registry(KB_DIR)
        return _build_bm25(reg)

    def test_returns_three_items(self, bm25):
        assert len(bm25) == 3

    def test_section_ids_match_registry(self, bm25):
        reg = _load_registry(KB_DIR)
        section_ids, _, _ = bm25
        assert set(section_ids) == set(reg.keys())

    def test_score_is_float(self, bm25):
        section_ids, corpus, bm25_fn = bm25
        score = bm25_fn(["agreement", "terminate"], corpus[0])
        assert isinstance(score, float)

    def test_relevant_query_scores_higher(self, bm25):
        reg = _load_registry(KB_DIR)
        section_ids, corpus, bm25_fn = bm25
        # S27 is about restraint of trade — should score higher for trade query
        s27_idx = section_ids.index("ICA_S27") if "ICA_S27" in section_ids else None
        if s27_idx is None:
            pytest.skip("ICA_S27 not in index")
        relevant_score = bm25_fn(["restraint", "trade", "void"], corpus[s27_idx])
        irrelevant_score = bm25_fn(["bailee", "bailment", "goods"], corpus[s27_idx])
        assert relevant_score >= irrelevant_score


# ---------------------------------------------------------------------------
# _STATUTE_MAP
# ---------------------------------------------------------------------------

class TestStatuteMap:
    def test_all_types_have_entries(self):
        expected_types = [
            "NonCompete", "ForceMajeure", "Termination", "Indemnification",
            "Arbitration", "Confidentiality", "LiabilityCap", "IPAssignment",
            "PaymentTerms", "Renewal",
        ]
        for t in expected_types:
            assert t in _STATUTE_MAP

    def test_noncompete_maps_to_s27(self):
        assert "ICA_S27" in _STATUTE_MAP["NonCompete"]

    def test_force_majeure_maps_to_s56(self):
        assert "ICA_S56" in _STATUTE_MAP["ForceMajeure"]

    def test_termination_maps_to_s73(self):
        assert "ICA_S73" in _STATUTE_MAP["Termination"]

    def test_indemnification_maps_to_s124(self):
        assert "ICA_S124" in _STATUTE_MAP["Indemnification"]

    def test_statute_ids_exist_in_registry(self):
        reg = _load_registry(KB_DIR)
        for ctype, sids in _STATUTE_MAP.items():
            for sid in sids:
                assert sid in reg, f"Statute {sid} (for {ctype}) missing from KB"

    def test_extended_types_have_guaranteed_sections(self):
        for ctype in ("AntiAssignment", "Exclusivity", "LiquidatedDamages", "RenewalTerm"):
            assert ctype in _STATUTE_MAP
            assert len(_STATUTE_MAP[ctype]) >= 1


# ---------------------------------------------------------------------------
# Cached artifacts + graceful degradation (no FAISS required)
# ---------------------------------------------------------------------------

class TestKbCacheAndFallback:
    def test_load_kb_artifacts_without_faiss(self):
        cache: dict = {}
        artifacts = load_kb_artifacts(kb_dir=KB_DIR, cache=cache)
        assert artifacts["registry"]
        assert artifacts["bm25_fn"] is not None
        # FAISS index may be absent in CI; BM25 + statute map must still work
        assert "bm25_corpus" in artifacts

    def test_load_kb_artifacts_uses_cache(self):
        cache: dict = {}
        first = load_kb_artifacts(kb_dir=KB_DIR, cache=cache)
        second = load_kb_artifacts(kb_dir=KB_DIR, cache=cache)
        assert first is second
        assert len(cache) == 1

    def test_retrieve_statutes_without_embeddings(self):
        clauses = [{
            "clause_id": "t1",
            "clause_text": (
                "The employee shall not engage in any competing business "
                "activities for two years after termination."
            ),
            "clause_type": "NonCompete",
            "risk_level": "HIGH",
        }]
        cache: dict = {}
        enriched = retrieve_statutes(clauses, kb_dir=KB_DIR, cache=cache)
        assert len(enriched) == 1
        sections = enriched[0]["retrieved_sections"]
        assert len(sections) >= 1
        assert any(s["section_id"] == "ICA_S27" for s in sections)


def test_statute_map_sections_always_make_the_cut():
    # BM25 strongly prefers payment sections here; the Arbitration map's three sections must still all
    # be returned (before the fix ARB_S11 at map rank 3 lost to BM25's rank-1 section).
    clause = {"clause_id": "g1", "clause_type": "Arbitration",
              "clause_text": "Payment of the price and interest on delayed payment shall be made by the debtor."}
    got = retrieve_statutes([clause], kb_dir=KB_DIR, top_k=3, cache={})[0]["retrieved_sections"]
    assert {s["section_id"] for s in got} == {"ICA_S28", "ARB_S8", "ARB_S11"}


def test_novation_maps_to_s62():
    assert _STATUTE_MAP["Novation"] == ["ICA_S62"] and _STATUTE_MAP["Jurisdiction"] == ["ICA_S28"]


def test_statute_map_section_ranks_first_over_agreeing_noisy_lists():
    # Dispute/legal-proceedings wording pulls ICA S.28 to rank 1 in both BM25 and FAISS; for a
    # non-compete the curated map section (S.27) must still come first.
    clause = {"clause_id": "r1", "clause_type": "NonCompete",
              "clause_text": "No party shall be restricted from enforcing its rights by legal proceedings in the "
                             "ordinary tribunals, and the parties agree the time limit to enforce rights is absolute."}
    got = retrieve_statutes([clause], kb_dir=KB_DIR, top_k=5, cache={})[0]["retrieved_sections"]
    assert got[0]["section_id"] == "ICA_S27" and got[0]["source"] == "statute_map"
