"""
label_studio/sheet_to_export.py
===============================
Turn the verified rows of a pre-label sheet (prelabels_50.csv) into the Label Studio export
format that apply_labels.py reads, so labels can be applied without running Label Studio.

Only rows with "Y" in the VERIFIED column are exported. For each field, your_* wins over ai_*,
so a row you only marked Y keeps the AI pre-label you checked, and a row you corrected keeps your
correction. Every exported row is tagged annotation_method = "ai_prelabel_human_verified".

Usage:
    python label_studio/sheet_to_export.py                 # prelabels_50.csv -> annotations_export.json
    python label_studio/apply_labels.py --dry-run          # preview, then run without --dry-run
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent
FIELDS = ("text_source", "clause_type_fixed", "risk_level_fixed", "statute_reference")


def convert(sheet: Path, tasks_path: Path) -> list[dict]:
    tasks = json.loads(tasks_path.read_text(encoding="utf-8"))
    out = []
    with open(sheet, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row.get("VERIFIED (Y)", "").strip().upper() != "Y":
                continue
            data = dict(tasks[int(row["task_index"])]["data"], annotation_method="ai_prelabel_human_verified")
            if data["contract_id"] != row["contract_id"]:
                raise ValueError(f"row {row['n']}: task_index {row['task_index']} is not {row['contract_id']}")
            val = {k: (row[f"your_{k}"].strip() or row[f"ai_{k}"].strip()) for k in FIELDS}
            result = [{"from_name": "text_source", "value": {"choices": [val["text_source"]]}}]
            if val["text_source"] == "verbatim_contract":
                for k in ("clause_type_fixed", "risk_level_fixed"):
                    result.append({"from_name": k, "value": {"choices": [val[k] or "no_change"]}})
                if val["statute_reference"]:
                    result.append({"from_name": "statute_reference", "value": {"text": [val["statute_reference"]]}})
            out.append({"data": data, "annotations": [{"result": result}]})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", default=str(HERE / "prelabels_50.csv"))
    ap.add_argument("--tasks", default=str(HERE / "import_tasks.json"))
    ap.add_argument("--out", default=str(HERE / "annotations_export.json"))
    a = ap.parse_args()
    export = convert(Path(a.sheet), Path(a.tasks))
    Path(a.out).write_text(json.dumps(export, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(export)} verified rows -> {a.out}")


if __name__ == "__main__":
    main()
