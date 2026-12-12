"""
tests/test_apply_labels.py
==========================
label_studio/apply_labels.py must not lose rows that share a contract_id (18 ids repeat in
data/processed/clauses.jsonl).
"""
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "apply_labels", Path(__file__).resolve().parents[1] / "label_studio" / "apply_labels.py")
apply_labels = importlib.util.module_from_spec(spec)
spec.loader.exec_module(apply_labels)


def choice(name, value):
    return {"from_name": name, "value": {"choices": [value]}}


def task(cid, text, *result, **extra):
    return {"data": {"contract_id": cid, "clause_text": text, **extra}, "annotations": [{"result": list(result)}]}


def test_duplicate_ids_keep_both_rows_and_update_only_the_matching_one(tmp_path, monkeypatch):
    rows = [{"contract_id": "a_0", "clause_text": "first", "clause_type": "X"},
            {"contract_id": "a_0", "clause_text": "second", "clause_type": "X"},
            {"contract_id": "b_0", "clause_text": "noise", "clause_type": "Y"}]
    path = tmp_path / "clauses.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    monkeypatch.setattr(apply_labels, "CLAUSES_PATH", path)
    export = [
        task("a_0", "second", choice("text_source", "verbatim_contract"), choice("clause_type_fixed", "Arbitration"),
             annotation_method="ai_prelabel_human_verified"),
        task("b_0", "noise", choice("text_source", "court_discourse")),
    ]
    (tmp_path / "export.json").write_text(json.dumps(export), encoding="utf-8")

    apply_labels.apply(tmp_path / "export.json")

    out = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()]
    assert [r["clause_text"] for r in out] == ["first", "second"]          # b_0 excluded, first kept
    assert out[0]["clause_type"] == "X" and "verified" not in out[0]
    assert out[1]["clause_type"] == "Arbitration" and out[1]["verified"] is True
    assert out[1]["annotation_method"] == "ai_prelabel_human_verified"


def test_sheet_exports_only_verified_rows_and_your_value_wins(tmp_path):
    spec2 = importlib.util.spec_from_file_location(
        "sheet_to_export", Path(__file__).resolve().parents[1] / "label_studio" / "sheet_to_export.py")
    s2e = importlib.util.module_from_spec(spec2)
    spec2.loader.exec_module(s2e)
    tasks = [{"data": {"contract_id": "a_0", "clause_text": "t0"}}, {"data": {"contract_id": "b_0", "clause_text": "t1"}}]
    (tmp_path / "tasks.json").write_text(json.dumps(tasks), encoding="utf-8")
    head = ["n", "task_index", "contract_id", "ai_text_source", "ai_clause_type_fixed", "ai_risk_level_fixed",
            "ai_statute_reference", "VERIFIED (Y)", "your_text_source", "your_clause_type_fixed",
            "your_risk_level_fixed", "your_statute_reference"]
    rows = [["1", "0", "a_0", "verbatim_contract", "no_change", "no_change", "", "y", "", "Arbitration", "", ""],
            ["2", "1", "b_0", "court_discourse", "", "", "", "", "", "", "", ""]]   # not verified -> skipped
    (tmp_path / "s.csv").write_text("\n".join(",".join(r) for r in [head, *rows]), encoding="utf-8")

    out = s2e.convert(tmp_path / "s.csv", tmp_path / "tasks.json")

    assert len(out) == 1 and out[0]["data"]["annotation_method"] == "ai_prelabel_human_verified"
    res = {r["from_name"]: r["value"] for r in out[0]["annotations"][0]["result"]}
    assert res["clause_type_fixed"]["choices"] == ["Arbitration"] and res["risk_level_fixed"]["choices"] == ["no_change"]
