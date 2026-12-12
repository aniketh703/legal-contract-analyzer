"""
tests/test_segmenter.py
=======================
Unit tests for pipeline/segmenter.py
"""
import pytest
from pipeline.segmenter import (
    segment_contract,
    _clean,
    _split_into_segments,
    _extract_text_from_pdf,
    _MIN_NATIVE_PDF_CHARS,
)


# ---------------------------------------------------------------------------
# _clean
# ---------------------------------------------------------------------------

class TestClean:
    def test_fixes_hyphenated_linebreaks(self):
        assert _clean("obliga-\ntion") == "obligation"

    def test_collapses_blank_lines(self):
        result = _clean("a\n\n\n\nb")
        assert "\n\n\n" not in result

    def test_strips_nbsp(self):
        result = _clean("hello\xa0world")
        assert "\xa0" not in result

    def test_returns_stripped_text(self):
        result = _clean("   hello   ")
        assert result == "hello"


# ---------------------------------------------------------------------------
# segment_contract — basic behaviour
# ---------------------------------------------------------------------------

class TestPdfOcrFallback:
    def test_uses_ocr_when_native_text_is_short(self, monkeypatch):
        monkeypatch.setattr(
            "pipeline.segmenter._extract_text_from_pdf_native",
            lambda _path: "short",
        )
        monkeypatch.setattr(
            "pipeline.segmenter._extract_text_from_pdf_ocr",
            lambda _path: "x" * (_MIN_NATIVE_PDF_CHARS + 50),
        )
        result = _extract_text_from_pdf("dummy.pdf")
        assert len(result) > _MIN_NATIVE_PDF_CHARS

    def test_keeps_native_when_sufficient(self, monkeypatch):
        native = "a" * (_MIN_NATIVE_PDF_CHARS + 10)
        monkeypatch.setattr(
            "pipeline.segmenter._extract_text_from_pdf_native",
            lambda _path: native,
        )
        monkeypatch.setattr(
            "pipeline.segmenter._extract_text_from_pdf_ocr",
            lambda _path: "should not win",
        )
        assert _extract_text_from_pdf("dummy.pdf") == native


class TestSegmentContract:
    def test_raises_without_path_or_text(self):
        with pytest.raises(ValueError):
            segment_contract()

    def test_returns_list(self, simple_contract):
        result = segment_contract(text=simple_contract, doc_id="test")
        assert isinstance(result, list)

    def test_extracts_multiple_clauses(self, simple_contract):
        result = segment_contract(text=simple_contract, doc_id="test")
        assert len(result) >= 5

    def test_clause_dict_has_required_keys(self, simple_contract):
        result = segment_contract(text=simple_contract, doc_id="test")
        required = {"clause_id", "clause_text", "heading", "char_start", "char_end"}
        for clause in result:
            assert required.issubset(clause.keys()), f"Missing keys in {clause}"

    def test_clause_ids_are_unique(self, simple_contract):
        result = segment_contract(text=simple_contract, doc_id="test")
        ids = [c["clause_id"] for c in result]
        assert len(ids) == len(set(ids))

    def test_clause_ids_use_doc_id_prefix(self, simple_contract):
        result = segment_contract(text=simple_contract, doc_id="mycontract")
        assert all(c["clause_id"].startswith("mycontract_") for c in result)

    def test_no_clause_shorter_than_min(self, simple_contract):
        result = segment_contract(text=simple_contract, doc_id="test")
        assert all(len(c["clause_text"]) >= 80 for c in result)

    def test_no_clause_longer_than_max(self, simple_contract):
        result = segment_contract(text=simple_contract, doc_id="test")
        assert all(len(c["clause_text"]) <= 2000 for c in result)

    def test_minimal_contract_returns_clauses(self, minimal_contract):
        result = segment_contract(text=minimal_contract, doc_id="min")
        assert len(result) >= 1

    def test_empty_text_returns_empty_list(self, unparseable_text):
        result = segment_contract(text=unparseable_text, doc_id="empty")
        assert result == []

    def test_auto_generates_doc_id(self, simple_contract):
        result = segment_contract(text=simple_contract)
        assert all("_c" in c["clause_id"] for c in result)

    def test_detects_termination_content(self, simple_contract):
        result = segment_contract(text=simple_contract, doc_id="test")
        all_text = " ".join(c["clause_text"] for c in result).lower()
        assert "terminate" in all_text

    def test_detects_arbitration_content(self, simple_contract):
        result = segment_contract(text=simple_contract, doc_id="test")
        all_text = " ".join(c["clause_text"] for c in result).lower()
        assert "arbitration" in all_text


def test_short_real_clauses_kept_but_bare_headings_dropped():
    text = ("8. GOVERNING LAW\n8.1 This Agreement shall be governed by the laws of India.\n\n"
            "9. PAYMENT TERMS\n9.1 The Client shall pay all invoices within thirty (30) days of receipt.\n")
    got = [c["clause_text"] for c in segment_contract(text=text)]
    assert got == ["8.1 This Agreement shall be governed by the laws of India.",
                   "9.1 The Client shall pay all invoices within thirty (30) days of receipt."]


def test_long_numbered_line_keeps_words_whole():
    # The numbered-heading pattern captures at most ~80 characters of the line; folding the
    # heading back into the body must not insert a space where that cut falls mid-word.
    line = ("2.1 Each party agrees to keep confidential all proprietary information disclosed by the "
            "other party and shall not disclose such information to any third party.")
    (clause,) = segment_contract(text="2. CONFIDENTIALITY\n" + line + "\n")
    assert clause["clause_text"] == line


def test_demo_contract_text_survives_segmentation():
    from app.main import DEMO_CONTRACT
    words = set(DEMO_CONTRACT.split())
    for clause in segment_contract(text=DEMO_CONTRACT):
        for word in clause["clause_text"].split():
            assert word in words, f"segmenter created {word!r} in {clause['clause_text']!r}"
