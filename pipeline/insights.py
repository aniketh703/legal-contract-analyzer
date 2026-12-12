"""
pipeline/insights.py
====================
Contract-level insights for the web UI's side panel, computed from the enriched clauses:
overall risk score, risk distribution, top issues, and standard clauses that are missing.

The score is a plain heuristic, not a legal judgement: the weighted share of risky clauses,
HIGH = 3, MEDIUM = 1, LOW = 0, scaled so a contract of only HIGH-risk clauses scores 100.
"""

from __future__ import annotations

import re

from pipeline.generator import _ACTIONS, _build_explanation

RISK_WEIGHT = {"HIGH": 3, "MEDIUM": 1, "LOW": 0}

# (label, clause types that satisfy it, why it matters when missing)
EXPECTED_CLAUSES = [
    ("Termination", {"Termination", "TerminationForConvenience"},
     "No agreed way for either party to exit the contract."),
    ("Governing law", {"GoverningLaw"},
     "Which law applies to the contract may be disputed."),
    ("Dispute resolution", {"Arbitration", "Jurisdiction"},
     "No agreed forum or arbitration, so disputes go to ordinary courts."),
    ("Confidentiality", {"Confidentiality"},
     "Business information shared under the contract is not protected."),
    ("Limitation of liability", {"LiabilityCap"},
     "Damages for breach are open-ended under ICA S.73."),
    ("Indemnity", {"Indemnification"},
     "Who bears third-party claims (ICA S.124-125) is left unclear."),
    ("Force majeure", {"ForceMajeure"},
     "Relief for events beyond control rests only on frustration (ICA S.56)."),
    ("Payment terms", {"PaymentTerms"},
     "No agreed due dates or late-payment interest."),
]


def _plain(html: str) -> str:
    return re.sub(r"<[^>]+>", "", html or "").strip()


def risk_score(clauses: list[dict]) -> int:
    if not clauses:
        return 0
    weight = sum(RISK_WEIGHT.get(c.get("risk_level", "MEDIUM"), 1) for c in clauses)
    return round(100 * weight / (3 * len(clauses)))


def clause_view(c: dict) -> dict:
    """The fields the UI needs for one clause, with the template explanation as plain text."""
    ctype = c.get("clause_type", "Unknown")
    sections = c.get("retrieved_sections", [])
    return {
        "clause_id": c.get("clause_id", ""),
        "clause_text": c.get("clause_text", ""),
        "heading": c.get("heading", ""),
        "start": c.get("char_start"),
        "end": c.get("char_end"),
        "clause_type": ctype,
        "risk_level": c.get("risk_level", "MEDIUM"),
        "sections": [{"section_id": s["section_id"], "title": s.get("title", ""), "source": s.get("source", "")}
                     for s in sections],
        "explanation": _plain(_build_explanation(ctype, sections)),
        "action": _plain(_ACTIONS.get(ctype, _ACTIONS["Unknown"])),
    }


def build_insights(clauses: list[dict], top_n: int = 3) -> dict:
    score = risk_score(clauses)
    counts = {lvl: sum(1 for c in clauses if c.get("risk_level") == lvl) for lvl in ("HIGH", "MEDIUM", "LOW")}
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    ranked = sorted(enumerate(clauses), key=lambda ic: (order.get(ic[1].get("risk_level"), 1), ic[0]))
    top = [{"clause_id": c.get("clause_id", ""), "clause_type": c.get("clause_type", "Unknown"),
            "risk_level": c.get("risk_level", "MEDIUM"),
            "action": _plain(_ACTIONS.get(c.get("clause_type"), _ACTIONS["Unknown"]))}
           for _, c in ranked if c.get("risk_level") in ("HIGH", "MEDIUM")][:top_n]
    present = {c.get("clause_type") for c in clauses}
    missing = [{"label": label, "why": why} for label, types, why in EXPECTED_CLAUSES if not present & types]
    return {
        "score": score,
        "level": "High" if score >= 60 else "Medium" if score >= 30 else "Low",
        "counts": counts,
        "total": len(clauses),
        "top_issues": top,
        "missing": missing,
    }
