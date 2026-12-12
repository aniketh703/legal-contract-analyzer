"""
app/main.py
===========
Flask web app for the Legal Contract Analyzer.

Routes:
    GET  /           — Upload page
    GET  /health     — Liveness check (JSON)
    POST /analyse    — Run pipeline, return HTML report
    GET  /report     — Last report.html
    GET  /report/<task_id> — Report from one /analyse/async run (works in public mode too)
    GET  /export/json — Last analysis.json download
    GET  /demo       — Built-in sample contract
    POST /v2/clause  — v2 verified-LLM analysis of one clause (JSON in/out)
    POST /api/analyse, GET /api/demo — analysis as JSON for the web UI (nothing written to disk)
    GET  /v2.js      — script behind the "Analyse with v2" buttons

Run:
    python app/main.py
    # or from project root:
    flask --app app.main run --port 5000

Production (set FLASK_DEBUG=0 or unset; use a WSGI server):
    pip install gunicorn
    gunicorn -w 2 -b 127.0.0.1:5000 "app.main:app"
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
import uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from flask import Flask, jsonify, render_template, request, Response, send_file

# Allow imports from project root
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline.pipeline import analyse_contract, run_pipeline
from pipeline.document_gate import CONTRACT_GATE_MESSAGE
from pipeline.disclaimer import LEGAL_DISCLAIMER_TEXT
from pipeline.generator import _V2_SCRIPT
from pipeline.insights import _plain, build_insights, clause_view
from pipeline.classifier import classify_clauses
from pipeline.retriever import ARTIFACT_CACHE, retrieve_statutes
from pipeline.llm_client import LLMError, client_from_env
from pipeline.llm_generator import MAX_CLAUSE_CHARS, generate_clause_analysis

app = Flask(__name__, template_folder="templates")
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB limit

ALLOWED_EXTENSIONS = {".pdf", ".txt"}

# On a public deploy the single shared report.html/analysis.json would show one visitor's contract to the next.
PUBLIC = os.environ.get("LCA_PUBLIC", "0") == "1"
ARTIFACT_DIR = None if PUBLIC else ROOT

_EXECUTOR = ThreadPoolExecutor(max_workers=4)
_TASKS: dict[str, dict] = {}


def _allowed(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def _v2_backend() -> str | None:
    """
    LLM backend for /v2/clause, or None when this deployment has none.
    Locally the default is the Ollama model. A public deploy (the Docker image) ships no Ollama
    server, so there v2 is on only when LCA_LLM_BACKEND names a reachable backend.
    """
    backend = os.environ.get("LCA_LLM_BACKEND", "").strip()
    if backend:
        return backend
    return None if PUBLIC else "ollama"


V2_UNAVAILABLE = "v2 is not available on this deployment: no LLM backend is configured (set LCA_LLM_BACKEND)."


@app.route("/")
def index():
    return render_template("index.html", public=PUBLIC, v2_enabled=_v2_backend() is not None)


@app.route("/health")
def health():
    """Liveness probe for deployments and smoke checks."""
    return jsonify({"status": "ok"}), 200


@app.route("/analyse", methods=["POST"])
def analyse():
    file = request.files.get("contract")

    if not file or not file.filename:
        return Response("No file uploaded.", status=400)

    if not _allowed(file.filename):
        return Response("Only PDF and TXT files are supported.", status=400)

    suffix = Path(file.filename).suffix.lower()

    # Save to a temp file so the pipeline can read it
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        file.save(tmp.name)
        tmp_path = tmp.name

    try:
        html, clauses = run_pipeline(
            path=tmp_path,
            contract_name=file.filename,
            use_embeddings=True,
            artifact_dir=ARTIFACT_DIR,
        )
        if not clauses:
            if html == CONTRACT_GATE_MESSAGE or (
                html and "does not appear to be a legal contract" in html
            ):
                return Response(html, status=422)
            return Response(
                "No clauses could be extracted. Check that the file contains readable contract text.",
                status=422,
            )
        return Response(html, mimetype="text/html")
    except Exception as e:
        app.logger.error(f"Pipeline error: {e}", exc_info=True)
        return Response(f"Analysis failed: {e}", status=500)
    finally:
        os.unlink(tmp_path)


def _run_pipeline_async(task_id: str, file_path: str, filename: str):
    try:
        html, clauses = run_pipeline(
            path=file_path,
            contract_name=filename,
            use_embeddings=True,
            artifact_dir=ARTIFACT_DIR,
            use_llm_summary=True,  # Optional P2 feature enabled here
        )
        if not clauses:
            _TASKS[task_id] = {"status": "error", "message": "No clauses extracted. Check that the file contains readable contract text."}
        else:
            _TASKS[task_id] = {"status": "done", "html": html}
    except Exception as e:
        app.logger.error(f"Async Pipeline error: {e}", exc_info=True)
        _TASKS[task_id] = {"status": "error", "message": str(e)}
    finally:
        if os.path.exists(file_path):
            os.unlink(file_path)

@app.route("/analyse/async", methods=["POST"])
def analyse_async():
    file = request.files.get("contract")

    if not file or not file.filename:
        return jsonify({"error": "No file uploaded."}), 400

    if not _allowed(file.filename):
        return jsonify({"error": "Only PDF and TXT files are supported."}), 400

    suffix = Path(file.filename).suffix.lower()

    # Save to a temp file so the pipeline can read it
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        file.save(tmp.name)
        tmp_path = tmp.name

    task_id = str(uuid.uuid4())
    _TASKS[task_id] = {"status": "running"}
    _EXECUTOR.submit(_run_pipeline_async, task_id, tmp_path, file.filename)
    
    return jsonify({"task_id": task_id, "status": "running"}), 202


@app.route("/status/<task_id>")
def status(task_id: str):
    task = _TASKS.get(task_id)
    if not task:
        return jsonify({"error": "Task not found."}), 404
        
    if task["status"] == "running":
        return jsonify({"status": "running"})
    elif task["status"] == "error":
        return jsonify({"status": "error", "message": task["message"]})
    elif task["status"] == "done":
        # Public mode writes no report.html/analysis.json, so point at this task's own stored report.
        report_url = f"/report/{task_id}"
        if PUBLIC:
            message = f"Analysis complete. View {report_url}."
        else:
            message = f"Analysis complete. View {report_url} (also /report or /export/json)."
        return jsonify({"status": "done", "report_url": report_url, "message": message})


@app.route("/report/<task_id>")
def task_report(task_id: str):
    """Report from one /analyse/async run, kept in memory, so it works when no files are written."""
    task = _TASKS.get(task_id)
    if not task or task.get("status") != "done":
        return Response("No report for this task. Check /status/<task_id>.", status=404)
    return Response(task["html"], mimetype="text/html")



DEMO_CONTRACT = """
1. TERM AND TERMINATION
1.1 This Agreement shall commence on the Effective Date and continue for twelve (12) months.
1.2 Either party may terminate this Agreement upon thirty (30) days written notice in the event of a material breach that remains uncured.

2. CONFIDENTIALITY
2.1 Each party agrees to keep confidential all proprietary information disclosed by the other party and shall not disclose such information to any third party without prior written consent.

3. INDEMNIFICATION
3.1 The Service Provider shall indemnify and hold harmless the Client from any claims, damages, losses or expenses arising from breach or gross negligence.

4. NON-COMPETE
4.1 The Service Provider shall not engage in any competing business activities for a period of two (2) years after termination of this Agreement.

5. LIMITATION OF LIABILITY
5.1 In no event shall either party be liable for indirect or consequential damages.
5.2 The aggregate liability shall not exceed the total fees paid in the preceding six (6) months.

6. FORCE MAJEURE
6.1 Neither party shall be liable for delays caused by events beyond their reasonable control, including acts of God, war, or natural disasters.

7. ARBITRATION
7.1 All disputes shall be resolved by arbitration under the Arbitration and Conciliation Act, 1996, seated at New Delhi.

8. GOVERNING LAW
8.1 This Agreement shall be governed by the laws of India.

9. PAYMENT TERMS
9.1 The Client shall pay all invoices within thirty (30) days of receipt.
9.2 Late payments shall attract interest at 18% per annum from the due date.
"""


@app.route("/report")
def report():
    """Serve the last generated report.html from project root."""
    path = ROOT / "report.html"
    if not path.exists():
        return Response("No report available yet. Run an analysis first.", status=404)
    return send_file(path, mimetype="text/html")


@app.route("/export/json")
def export_json():
    """Download the last analysis as JSON."""
    path = ROOT / "analysis.json"
    if not path.exists():
        return Response("No analysis available yet. Run an analysis first.", status=404)
    return send_file(
        path,
        mimetype="application/json",
        as_attachment=True,
        download_name="contract_analysis.json",
    )


@app.route("/demo")
def demo():
    """Run pipeline on a built-in sample contract and return the report."""
    html, _ = run_pipeline(
        text=DEMO_CONTRACT,
        contract_name="Master Service Agreement (Demo)",
        use_embeddings=True,
        artifact_dir=ARTIFACT_DIR,
    )
    return Response(html, mimetype="text/html")


def _analysis_json(res: dict):
    """JSON for the web UI. Nothing is written to disk, so one visitor never sees another's contract."""
    if res["error"]:
        return jsonify({"error": _plain(res["error"])}), 422
    return jsonify({
        "contract_name": res["contract_name"],
        "text": res["text"],
        "clauses": [clause_view(c) for c in res["clauses"]],
        "insights": build_insights(res["clauses"]),
        "disclaimer": LEGAL_DISCLAIMER_TEXT,
    })


@app.route("/api/analyse", methods=["POST"])
def api_analyse():
    file = request.files.get("contract")
    if not file or not file.filename:
        return jsonify({"error": "No file uploaded."}), 400
    if not _allowed(file.filename):
        return jsonify({"error": "Only PDF and TXT files are supported."}), 400
    with tempfile.NamedTemporaryFile(suffix=Path(file.filename).suffix.lower(), delete=False) as tmp:
        file.save(tmp.name)
        tmp_path = tmp.name
    try:
        return _analysis_json(analyse_contract(path=tmp_path, contract_name=file.filename))
    except Exception as e:
        app.logger.error(f"Pipeline error: {e}", exc_info=True)
        return jsonify({"error": f"Analysis failed: {e}"}), 500
    finally:
        os.unlink(tmp_path)


@app.route("/api/demo")
def api_demo():
    return _analysis_json(analyse_contract(text=DEMO_CONTRACT, contract_name="Master Service Agreement (Demo)"))


@app.route("/v2.js")
def v2_js():
    return Response(_V2_SCRIPT, mimetype="application/javascript")


# Same limit the prompt uses, so the model never sees a silently cut clause.
MAX_V2_CLAUSE_CHARS = MAX_CLAUSE_CHARS
# Which check stopped a refused clause, in pipeline order (keys are GenerationResult.checks counters).
_REFUSAL_LAYER = {"refused_by_gate": "retrieval gate", "llm_errors": "LLM unavailable",
                  "invalid_output": "invalid output", "refused_by_model": "model",
                  "refused_ungrounded": "grounding check"}


@app.route("/v2/clause", methods=["POST"])
def v2_clause():
    """
    v2 on one clause: classify and retrieve (same as the report), then the verified LLM generator.
    Per clause rather than per contract because a local model takes ~30 s per clause.
    Backend: LCA_LLM_BACKEND, default the local Ollama model (none in public mode, see _v2_backend).
    """
    payload = request.get_json(silent=True) or {}
    text = payload.get("clause_text")
    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "clause_text is required."}), 400
    if len(text.strip()) > MAX_V2_CLAUSE_CHARS:
        return jsonify({"error": f"Clause is longer than {MAX_V2_CLAUSE_CHARS} characters. "
                                 "Split it and analyse each part."}), 400
    backend = _v2_backend()
    if backend is None:
        return jsonify({"error": V2_UNAVAILABLE}), 503

    start = time.perf_counter()
    classified = classify_clauses([{"clause_id": "v2", "clause_text": text}], use_embeddings=True)
    sections = retrieve_statutes(classified, cache=ARTIFACT_CACHE)[0]["retrieved_sections"]
    ctype = classified[0].get("clause_type", "Unknown")
    try:
        client = client_from_env(backend)
    except LLMError as exc:
        return jsonify({"error": str(exc)}), 503
    res = generate_clause_analysis(text, ctype, sections, client)

    return jsonify({
        "clause_type": ctype,
        "sections": [{"section_id": s["section_id"], "title": s.get("title", ""), "source": s.get("source", "")}
                     for s in sections],
        "status": res.status,
        "refusal_reason": res.refusal_reason,
        "refused_by": next((v for k, v in _REFUSAL_LAYER.items() if res.checks.get(k)), None) if res.refused else None,
        "risk_level": res.risk_level,
        "enforceability": res.enforceability,
        "risks": res.risks,
        "recommended_action": res.recommended_action,
        "checks": {k: res.checks.get(k, 0) for k in
                   ("risks_total", "risks_dropped", "citations_unsupported", "quotes_ungrounded")},
        "model": res.model,
        "seconds": round(time.perf_counter() - start, 1),
    })


def _flask_debug() -> bool:
    return os.environ.get("FLASK_DEBUG", "0").strip().lower() in ("1", "true", "yes")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=_flask_debug())
