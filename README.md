# Legal Contract Analyzer

An end-to-end pipeline that accepts an Indian commercial contract (PDF or TXT), segments it into clauses, classifies each clause by type and risk level, retrieves the relevant sections of the **Indian Contract Act 1872**, and generates an HTML risk report with plain-English explanations.

---

## Architecture

```
User uploads contract (PDF / TXT)
        │
        ▼
  segmenter.py        → splits document into clause dicts
        │
        ▼
  classifier.py       → adds clause_type + risk_level
  (Stage 1: TF-IDF + LR ML model — 47 types, trained on CUAD + Indian data
   Stage 2: keyword rules fallback
   Stage 3: InLegalBERT embedding fallback)
        │
        ▼
  retriever.py        → adds retrieved_sections from ICA 1872 KB
  (statute map +        3-layer hybrid: statute map → FAISS → BM25
   FAISS + BM25 +       196 sections indexed (192 ICA + A&C Act
   RRF fusion)          S.8, S.11 + IT Act S.43A, S.79)
        │
        ▼
  generator.py        → v1: template HTML risk report (no LLM)
  llm_generator.py    → v2: local LLM (Gemma 4 via Ollama) writes JSON
                        analysis; citations and quotes are checked in code
                        against the retrieved sections, else it refuses
        │
        ▼
  Flask app           → serves report at /analyse (POST)
```

### Three data sources

| Source | Used for |
|--------|---------|
| **CUAD dataset** (US commercial contracts, ~9,400 labeled clauses) | Primary classifier training — 39 clause types, text-pattern recognition |
| **Hand-crafted Indian clauses** (251 examples, 8 types) | Supplemental training for the types CUAD lacks — Arbitration, Confidentiality, Indemnification, ForceMajeure, GST, StampDuty, SpecificPerformance, DPDP |
| **Indian Contract Act 1872 PDF** (+ Arbitration Act S.8, S.11; IT Act S.43A, S.79) | Knowledge base — 196 sections retrieved to explain risk |
| **Court-ruled gold set** (36 Indian Kanoon clauses) | Evaluation only — sections each court applied and its outcome (`data/eval/`) |

> **Note on training data:** The CUAD dataset originates from US commercial contracts. It is used solely for *clause type detection* — identifying what kind of clause a piece of text is. This task is largely language-pattern-based and transfers well across jurisdictions. The Indian-law risk analysis (ICA statute mapping, risk explanations, recommended actions) is handled entirely by `retriever.py` and `generator.py`, which are built specifically for the Indian Contract Act 1872.

> **Two separate uses of InLegalBERT, not to be confused:** Stage 3 above uses a pretrained (not fine-tuned) InLegalBERT purely for embedding similarity against curated examples, inside the live pipeline. Separately, `pipeline/train_classifier_bert.py` *fine-tunes* InLegalBERT as a standalone sequence classifier to evaluate against the TF-IDF+LR baseline (see "Key findings" below) — this fine-tuned model is an evaluation/research result, not yet wired into `classify_clauses()`.

---

## Repository layout

```
app/                  Flask web app (main.py + templates/)
pipeline/
  classifier.py       3-stage classifier: ML → keyword rules → embedding
  train_classifier.py train TF-IDF + LR model from labeled CSV data
  segmenter.py        clause segmentation
  retriever.py        ICA 1872 statute retrieval (statute map + FAISS + BM25)
  generator.py        v1: template HTML report generation
  llm_generator.py    v2: verified LLM generator (citation + quote checks, refusals)
  llm_client.py       LLM backends: Ollama (local Gemma 4 E4B), Vertex AI
data/
  raw/                330 Indian Kanoon judgment JSONs (git-ignored)
  processed/          clauses.jsonl — curated clause examples
  legal_contract_clauses.csv  CUAD training data (9.4k labeled clauses) for train_classifier.py
  samples/kanoon_pages/  saved Indian Kanoon pages (search results, a judgment, a fragment view)
  eval/               gold eval set spec + tooling inputs (never used for training)
  indian_clauses.csv  251 hand-crafted Indian contract examples (8 types CUAD lacks: Arbitration, Confidentiality,
                      Indemnification, ForceMajeure, GST, StampDuty, SpecificPerformance, DPDP)
  create_indian_clauses.py  script that generates indian_clauses.csv
knowledge_base/       FAISS index + BM25 index + chunk_registry.json (196 sections)
evaluation/           classifier/retriever evals, compare_analyzers.py (v1 vs v2 on the gold set), results/
label_studio/         import_tasks.json (212 tasks), prepare_import.py
models/               tfidf_vectorizer.pkl, clause_classifier.pkl, risk_map.json
mcp_server/           MCP server exposing the pipeline as 3 agent tools
paper/                IEEE (main.tex) and Springer LNNS (main_springer.tex) papers
deploy/               Hugging Face Spaces upload script
tests/                295 tests (pytest)
notebooks/            exploration notebooks + Colab fine-tune (and its executed copy with outputs)
docs/report/          project report .docx files and the scripts that built them
build_knowledge_base.py   one-time KB build script
requirements.txt
```

---

## Setup (Windows)

### 1. Create and activate a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -U pip
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

Optional: `faiss-cpu` enables semantic retrieval; without it the retriever falls back to statute map + BM25. OCR for scanned PDFs needs `pytesseract`, Pillow, and system [Tesseract](https://github.com/tesseract-ocr/tesseract).

### 3. Build the knowledge base (one-time)

Requires the **Indian Contract Act 1872** PDF placed anywhere accessible:

```powershell
python build_knowledge_base.py --pdf path\to\indian_contract_act_1872.pdf
```

This produces `knowledge_base/chunk_registry.json`, `knowledge_base/faiss_index.bin`, and `knowledge_base/bm25_corpus.pkl` (192 ICA sections, plus A&C Act S.8, S.11 and IT Act S.43A, S.79 = 196 sections).

---

## Running the web app

```powershell
python app/main.py
```

Open **http://127.0.0.1:5000** in your browser.

| Route | Method | Description |
|-------|--------|-------------|
| `/` | GET | Upload UI |
| `/health` | GET | JSON liveness check (`{"status":"ok"}`) |
| `/analyse` | POST | Upload PDF/TXT → HTML risk report |
| `/demo` | GET | Built-in sample contract (no upload) |
| `/report` | GET | Last `report.html` |
| `/export/json` | GET | Download last `analysis.json` |
| `/analyse/async` | POST | Upload, analyse in the background; poll `/status/<id>`, then open `/report/<id>` |
| `/api/analyse`, `/api/demo` | POST / GET | Same analysis as JSON (used by the three-pane UI) |
| `/v2/clause` | POST | v2 verified LLM analysis of one clause (`{"clause_text": ...}`), about 30 s locally |

### v2: the verified local LLM (needed for the "Analyse with v2" button)

v2 runs Gemma 4 E4B locally through [Ollama](https://ollama.com), so contracts never leave the machine.

```powershell
ollama pull gemma4:e4b
ollama serve
# warm the model so the first v2 click is fast (keeps it loaded for 30 min)
curl -s http://localhost:11434/api/generate -d "{\"model\":\"gemma4:e4b\",\"prompt\":\"hi\",\"stream\":false,\"keep_alive\":\"30m\"}"
```

Locally the app uses Ollama by default. `LCA_LLM_BACKEND=vertex_openai` (with `GOOGLE_CLOUD_PROJECT` and Google application-default credentials) switches v2 to Gemma 4 on Vertex AI instead. With `LCA_PUBLIC=1` (the Docker image) v2 is off unless `LCA_LLM_BACKEND` is set, and the v2 buttons are hidden. v1 needs no LLM.

Each successful `/analyse` or `/demo` run saves `report.html` and `analysis.json` in the project root (git-ignored). Reports include a legal disclaimer and export links.

**Debug mode:** Off by default. Set `FLASK_DEBUG=1` for auto-reload and the Flask debugger.

**Scanned PDFs:** If embedded text extraction yields very little text, the segmenter attempts OCR when `pytesseract` and system Tesseract are installed.

### Production deployment (optional)

For anything beyond local dev, use a WSGI server instead of `app.run()`:

```powershell
pip install gunicorn
set FLASK_DEBUG=0
gunicorn -w 2 -b 0.0.0.0:5000 "app.main:app"
```

On Windows, use `waitress` if `gunicorn` is unavailable: `pip install waitress` then `waitress-serve --listen=127.0.0.1:5000 app.main:app`.

---

## Retraining the classifier

The ML classifier is pre-trained and saved in `models/`. To retrain (e.g. after adding more labeled data):

```powershell
# Regenerate the Indian supplemental CSV (if you edited create_indian_clauses.py)
python data/create_indian_clauses.py

# Retrain on CUAD (data/legal_contract_clauses.csv) + Indian supplemental data
python pipeline/train_classifier.py
```

The script prints a full per-type classification report and saves three files:
- `models/tfidf_vectorizer.pkl` — fitted TF-IDF vectorizer
- `models/clause_classifier.pkl` — trained Logistic Regression model
- `models/risk_map.json` — data-driven risk level per clause type

---

## Running the pipeline from the command line

```powershell
# Re-scrape Indian Kanoon data
python -m pipeline.scraper --mode all --max-per-type 25 --resume

# Re-curate clauses from raw JSONs
python -m pipeline.curate_clauses

# Regenerate Label Studio import tasks
python label_studio\prepare_import.py
```

---

## Evaluation

```powershell
# Classifier accuracy + per-type F1
venv\Scripts\python evaluation\evaluate_classifier.py

# Retriever Hit@5 (BM25 vs. statute map + BM25)
venv\Scripts\python evaluation\evaluate_retriever.py
```

Results are written to `evaluation/results/classifier_report.json` and `evaluation/results/retriever_report.json`.

```powershell
# v1 vs v2 on the court-ruled gold set (needs `ollama serve` and `ollama pull gemma4:e4b`)
venv\Scripts\python evaluation\compare_analyzers.py run --gold data\eval\kanoon_gold.csv --out-dir evaluation\results\compare --llm-backend ollama --contracts app\uploads\test_contract.txt

# after filling in review_blind.csv (don't open review_key.json first)
venv\Scripts\python evaluation\compare_analyzers.py score --out-dir evaluation\results\compare
```

`run` writes the automatic metrics (`v1_template.json`, `v2_gemma4_e4b.json`) and a blind hand-review sheet.

FAISS needs the `law-ai/InLegalBERT` model from Hugging Face (downloaded once, then cached). Without it the retriever falls back to statute map + BM25, and v1 on the gold set gives Hit@1 69%, Hit@3 90%, Hit@5 93%, MRR 0.77 instead of 76% / 93% / 97% / 0.82 (`--no-embeddings` gives the same fallback numbers). So FAISS adds two of the 29 clauses at Hit@1.

---

## Tests

```powershell
venv\Scripts\pytest tests\ -v
```

CI runs the same suite on push/PR (see `.github/workflows/ci.yml`). Offline env vars `HF_HUB_OFFLINE` and `TRANSFORMERS_OFFLINE` avoid Hugging Face downloads in CI.

---

## Key findings

### Retriever — measured against what courts actually applied

The old retriever eval (`evaluate_retriever.py`) reported **100% Hit@5** (BM25 alone: 23%). Its "expected section" per clause type is a hand-written dict by the same author as the statute map, so it mostly checked the map against itself.

The gold set `data/eval/kanoon_gold.csv` breaks that circle: **36 clauses quoted verbatim in Indian judgments (SC + 6 High Courts, 29 of them from 2024+)**, each with the sections the *court* applied and whether it enforced the clause. Against it the same retriever scored **55% Hit@5**. Per-row error analysis then found four bugs and a ranking problem; each row below adds one round of fixes (29 in-scope rows; v1 and v2 share the retriever):

| Stage | Hit@1 | Hit@3 | Hit@5 | MRR | Clause type correct |
|---|---|---|---|---|---|
| Baseline | 31% | 52% | 55% | 0.40 | 35% |
| + boilerplate filter reads heading only, map sections always kept, LD rule, Jurisdiction→S.28 | 34% | 62% | 76% | 0.49 | 55% |
| + Arbitration/Novation before Termination, Exclusivity / "at an end" / per-week-of-delay rules, Novation→S.62 | 38% | 76% | 97% | 0.59 | 68% |
| + statute-map sections ranked first | **76%** | **93%** | **97%** | **0.82** | 68% |

- **Biggest bug:** the "boilerplate" filter matched words like *parties* anywhere in the clause body, sending 7 of 29 real clauses (force majeure, arbitration, indemnity) to `Unknown`.
- **Hubness:** ICA S.28 is ~530 words (5× the median) and shares wording with most dispute clauses, so it topped FAISS for 9 rows and BM25 for 10. Two noisy lists agreeing (2/61 in RRF) outvoted the curated map's top section (1/61). Ranking map sections first fixed it with no weight to tune.
- **Honesty check:** these bugs were found on the same 36 rows they're scored on. The full classifier cascade on its labelled training clauses (never used to find bugs) also improved, CUAD 72.7% → 84.1% and Indian 73.3% → 96.4%, so the fixes didn't overfit the gold set. There is no separate court-ruled set for retrieval yet.

### v1 (template) vs v2 (verified local LLM) — same retrieval, 36 court-ruled clauses

| Metric | v1 template | v2 Gemma 4 E4B (local) |
|---|---|---|
| Citations matching the court's sections | 22% | **69%** |
| Citations not in the retrieved evidence | 0% | 0% |
| Out-of-scope clauses refused (of 7) | 0% | **43%** |
| In-scope clauses wrongly refused (of 25) | **0%** | 28% |
| Clauses answered (of 36) | 36 | 24 |
| Enforceability agrees with the court | — | 41% (7 of 17 decided) |
| Median time per clause | **0.2 s** | 34 s |
| Cost | 0 | 0 (runs locally) |

v2 gets there through three changes, none of them to the prompt: turning off Gemma's hidden reasoning (it used the whole token budget, giving 18 invalid outputs and 210 s per clause), counting over-long but verbatim quotes instead of dropping the risk, and the retrieval fixes above. With 36 rows one clause moves a rate by 3–14 points, so read these as directions, not decimals (Wilson 95% CIs are in the paper). Blind human review of 60 outputs: planned (`compare_analyzers.py run` writes the `review_blind.csv` sheet).

### Classifier — three separate evaluations, each measuring something different

There are three distinct numbers below because they answer three different questions. Conflating them (as an earlier version of this README did) overstates the model.

#### 1. Clean 47-class held-out benchmark (ML model only)

The primary, most trustworthy number: `models/clause_classifier.pkl` (TF-IDF + Logistic Regression) scored against a held-out 20% split of its own training data (CUAD + Indian supplemental), across **all 47 clause types**, with no keyword/embedding fallback involved. Run via `evaluation/evaluate_classifier_full47.py`.

| Metric | Score |
|---|---|
| Accuracy | **82.5%** |
| Macro F1 | **0.740** |
| Weighted F1 | **0.824** |
| Test set | 1,940 held-out clauses, 47 classes |

This is the number the InLegalBERT fine-tune (see below) is being compared against — same held-out split, same task.

#### 2. Real-world spot check (full production cascade: ML → keyword → embedding)

`evaluation/evaluate_classifier.py` scores the *entire* production cascade against real, messy scraped Indian-judgment text (`data/processed/clauses.jsonl`) — but only for the 12 clause types that scraping actually covers.

| Metric | Score |
|---|---|
| Accuracy | **42.9%** |
| Weighted F1 | **0.54** |
| Macro F1 | **0.352** |
| Test set | 212 real-world examples, 12 classes |

> **Why this dropped from the old "78.8%" figure:** the embedding fallback stage had a self-match leak — its reference pool included the very row being classified, so a clause could match itself at confidence 1.0. Fixed by switching to leave-one-out reference pooling (`--embeddings loo`, now the default). The 42.9% above is the honest number; the old 78.8%/83.2% figures were inflated by that leak. This is expected: real, messy production text is a genuinely harder task than a clean CUAD-style held-out split.

#### 3. InLegalBERT fine-tune — completed

`pipeline/train_classifier_bert.py` fine-tunes [`law-ai/InLegalBERT`](https://huggingface.co/law-ai/InLegalBERT) — a legal-domain pretrained transformer — on the identical held-out split as benchmark #1, to test whether domain pretraining beats a TF-IDF+LR baseline on this task. Fine-tuned for 4 epochs (lr 2e-5, batch 16, max_length 256) on a free Colab T4 GPU — 28 minutes, vs. the 12+ hour CPU-only estimate.

| Metric | TF-IDF + LR | InLegalBERT | Winner |
|---|---|---|---|
| Accuracy | 82.5% | **85.6%** | InLegalBERT (+3.1 pts) |
| Macro F1 | **0.740** | 0.708 | TF-IDF+LR (−0.032) |
| Weighted F1 | 0.824 | **0.847** | InLegalBERT (+0.023) |

> **Not just "BERT wins":** InLegalBERT beats the baseline on accuracy and weighted-F1, but loses on macro-F1 — it scores **0.00 F1 on 5 of the 47 classes**, all among the thinnest in the training set: `AffiliateLicenseLicensee` (support 8), `DPDP` (support 3), `IrrevocableOrPerpetualLicense` (support 5), `NoSolicitOfCustomers` (support 10), `UnlimitedAllYouCanEatLicense` (support 3). Four fine-tuning epochs was enough to fit the well-represented classes but not enough exposure for a 110M-parameter model to generalize past the majority-class prior on the long tail; the simpler TF-IDF baseline degrades more gracefully on those same thin classes. `DPDP` (India's 2023 Digital Personal Data Protection Act) is a genuinely consequential class to be silently useless on, despite the model winning on every aggregate metric except macro-F1 — a concrete argument for reporting class-balanced metrics by default. Full per-class report: `evaluation/results/inlegalbert_47class.json`.

---

## Design decisions

- **The LLM runs locally and is checked, not trusted** — v2 uses Gemma 4 through Ollama, so contracts never leave the machine and cost nothing. Every citation must be a retrieved section and every evidence quote must appear verbatim in it; anything else is dropped, and a clause with no grounded risk is refused. v1 (template, no LLM) stays as the fast, deterministic fallback.
- **Evaluate against courts, not against ourselves** — the court-ruled gold set replaced a self-written ground truth that had reported 100% Hit@5.
- **3-layer hybrid retriever** — statute map (guaranteed lookup) → FAISS (semantic) → BM25 (lexical), fused with Reciprocal Rank Fusion.
- **Label Studio annotation skipped** — 212 import tasks are prepared (`label_studio/import_tasks.json`) but annotation was not completed; classifier validation uses scraped labels.
- **Evaluation kept honest over impressive** — when the embedding-fallback self-match leak was found, the real-world spot-check number was left at its lower, correct value (42.9%) rather than kept at the inflated 78.8%. A clean 47-class held-out benchmark (82.5%) was added specifically so the upcoming InLegalBERT comparison has a fair, leak-free baseline.
