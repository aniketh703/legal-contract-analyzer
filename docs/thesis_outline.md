# Thesis outline: what goes where

**How to use this file.** This is a plan, not thesis text. Every bullet is a note or a fact. Write each
section yourself, in your own words, in `docs/report/MT24AAI187_Thesis_Template.docx`. Don't copy
sentences from here, the paper, the README, the slides or the study guide: the institute forbids AI-generated
thesis text and the plagiarism check will match copied wording.

Disclose this outline in your AI-use undertaking (for example: "an AI assistant helped plan the chapter
structure and check facts; all thesis text was written by me").

Target length: about 55–70 pages of chapters (Ch 1: 5–6, Ch 2: 8–10, Ch 3: 14–16, Ch 4: 7–8,
Ch 5: 14–16, Ch 6: 3–4). Figures go in with captions **below**; tables with captions **above**.
Cite as [1], [2] … numbered in order of first use.

Every number in this outline was checked against the files listed in the "Numbers sheet" at the end.

---

## Front matter (write these last)

### Abstract (one page, about 250–300 words)
- Problem: Indian SMEs sign contracts without legal review; existing tools are US-trained and don't link to Indian statutes
- What you built: clause segmentation → classification (47 types) → statute retrieval (3 layers) → explanation (v1 template, v2 verified local LLM)
- The evaluation story in one line each: circular 100% → court-ruled 55% Hit@5; fixes → Hit@1 76%, Hit@5 97%
- v2 vs v1: citation precision 69% vs 22%, zero unsupported citations, refuses 43% of out-of-scope clauses
- One line on the classifier: leak fix 78.8% → 42.9%; TF-IDF kept over fine-tuned InLegalBERT (macro-F1 0.740 vs 0.708)
- Tested on 17 real Indian contracts: all analysed without errors
- End with what it is: a first-pass risk screen, not legal advice

### Nomenclature (full forms, alphabetical; Ma'am asked for these)
AI, API, BERT, BM25, CI (confidence interval), CUAD, EPC, FAISS, GST, Hit@k, HTML, ICA, IT Act, JSON, KB,
LLM, LR (logistic regression), MCP, MRR, MSME/SME, NDA, NLP, OCR, OOS (out of scope), PDF, RAG, RRF,
SLA, TF-IDF, UI, v1/v2. Symbols: k (RRF constant = 60), rank_r(d), n (rows).

### List of Publications
- V. Aniketh and M. A. Radke, "Statute-Grounded Risk Analysis of Indian Commercial Contracts: Hybrid Retrieval,
  Verified LLM Generation, and a Court-Ruled Evaluation Set", submitted to ICIVC 2027 (Springer LNNS), result awaited.
  (Only write "submitted" once you have the CMT paper ID.)

### Acknowledgement
- Ma'am (Dr. Mansi A. Radke), department, institute, family. Your own words entirely.

---

## Chapter 1 Introduction

### 1.1 Background
- MSMEs/SMEs sign vendor, service, lease, NDA, employment contracts, usually without a lawyer
- Governing law: Indian Contract Act, 1872 [ICA]; a clause's effect often turns on one section
- Three examples to explain in your words: non-compete → S.27 (void); liquidated damages → S.74 (reasonable compensation); ouster of courts → S.28

### 1.2 Problem statement
- Existing contract-AI tools: trained on US data (CUAD), can name a clause type but can't connect it to the Indian section
- Gap: no tool that (a) types the clause, (b) finds the governing Indian section, (c) explains the risk with evidence

### 1.3 Motivation: "how do we know it works?"
- Earlier (Phase I) evaluation said 100% Hit@5, but expected answers were written by the same person who wrote the statute map → circular
- Your motivation: replace self-written answers with what courts actually decided

### 1.4 Objectives (numbered list)
1. Segment and classify clauses of Indian commercial contracts
2. Retrieve the governing statute sections for each clause
3. Explain the risk, with every citation verifiable
4. Evaluate honestly, against court rulings
5. Deliver a usable web app (upload → highlights → per-clause analysis)

### 1.5 Contributions (match the paper's four)
- Court-ruled evaluation set (36 clauses)
- Error analysis that generalises (4 bugs + hubness; map-first ranking)
- Verified, refusing LLM generator (v2)
- Classifier evaluation rigour (leak fix; TF-IDF vs InLegalBERT)

### 1.6 Scope and limitations (short)
- Statute text only (no case law); ICA + A&C Act S.8, S.11 + IT Act S.43A, S.79
- English-language, text-based PDFs (OCR fallback exists for scans)
- Not legal advice

### 1.7 Organisation of the thesis
- One line per chapter

---

## Chapter 2 Literature Review

For each work: what it did, what it showed, **what it doesn't do for Indian contracts** (that's the gap you fill).

### 2.1 Legal NLP and contract datasets
- CUAD [cuad2021]: 13,000+ expert annotations, 41 categories, US contracts; no Indian drafting or statutes
- Clause classification as a task; why CUAD types transfer (language patterns) but Indian-law concepts don't (GST, stamp duty, DPDP)

### 2.2 Legal language models
- BERT [devlin2019bert]: pretraining + fine-tuning
- LEGAL-BERT [legalbert2020]: continued pretraining on legal text helps
- InLegalBERT [inlegalbert2023]: ~5.4 million Indian court documents; benchmarks are judgment-level, you test at clause level

### 2.3 Information retrieval
- BM25 [bm252009]: lexical
- Dense retrieval with FAISS [faiss2019]: embeddings + nearest neighbours
- Reciprocal Rank Fusion [rrf2009]: merges rankings without training; formula in Ch 3
- Hubness [radovanovic2010hubs]: some points are near neighbours of many queries in high dimensions; explain it simply, you'll use it in Ch 5

### 2.4 Retrieval-augmented generation and grounding
- RAG [lewis2020rag]: generator conditioned on retrieved passages
- Problem: RAG alone doesn't guarantee the output is supported (hallucinated citations)
- Your angle: verify citations and quotes in code instead of trusting the model

### 2.5 Small local LLMs
- Gemma 4 [gemma4] via Ollama [ollama]: runs on a laptop, no data leaves the machine, zero marginal cost

### 2.6 Research gap (summary table)
- Suggested **Table 2.1**: rows = CUAD, LEGAL-BERT, InLegalBERT, RAG, your system; columns = Indian law? clause-level? statute retrieval? verified citations? court-ruled evaluation?

---

## Chapter 3 System Design and Methodology

**Figure 3.1:** `docs/thesis_figures/fig_pipeline.png` (whole pipeline). Refer to it at the start.

### 3.1 Overview
- Input PDF/TXT → segmenter → classifier → retriever → generator (v1 or v2) → web report
- Walk the reader through one clause end to end (e.g. a non-compete → NonCompete → S.27)

### 3.2 Text extraction and segmentation
- pdfplumber, PyMuPDF fallback, OCR (Tesseract) fallback for scanned PDFs
- Split at numbered or capitalised headings; drop fragments under 40 characters, and all-caps lines under 80 (headings)
- Document gate: rejects CVs and non-contracts; mention the fix (strong contract evidence overrides stray CV signals, found by testing real contracts)

### 3.3 Clause taxonomy
- 47 trained clause types (39 from CUAD + 8 Indian-specific: Arbitration, Confidentiality, Indemnification, ForceMajeure, GST, StampDuty, SpecificPerformance, DPDP), listed in `models/risk_map.json`
- Plus Novation (entire-agreement / supersession clauses): a keyword-rule-only type mapped to S.62, added during error analysis, not part of the 47 trained classes
- Each type has a risk level (HIGH/MEDIUM/LOW)
- Suggested **Table 3.1**: a sample of 10–12 types with risk level and mapped section

### 3.4 Three-stage classifier
- Stage 1: TF-IDF + multinomial logistic regression, accepted above probability 0.30, plus evidence check for strict types
- Stage 2: keyword rules with block-lists; ties go to the earlier rule (explain why Arbitration is placed first)
- Stage 3: cosine similarity of pretrained InLegalBERT embeddings to curated reference clauses
- Boilerplate (recitals, parties, execution) left untyped; checked on the **heading** only (the bug fix in Ch 5)

### 3.5 Knowledge base
- 196 sections: 192 ICA + A&C Act S.8, S.11 + IT Act S.43A, S.79
- Built from the official ICA text; chunk registry; FAISS index of mean-pooled InLegalBERT embeddings

### 3.6 Three-layer hybrid retriever
- Layer 1: curated statute map (clause type → sections), e.g. NonCompete→S.27, LiquidatedDamages→S.74, Novation→S.62, Jurisdiction→S.28
- Layer 2: FAISS (semantic); Layer 3: BM25 (lexical)
- RRF equation: RRF(d) = Σ 1/(k + rank_r(d)), k = 60 → number it as **Eq. 3.1**
- Map sections always kept and ranked first; FAISS/BM25 fill the rest; top 5 returned

### 3.7 Generator v1 (template)
- One template per clause type: explanation, first section with a description, recommended action
- Always answers, cites all five retrieved sections, ~0.2 s per clause

### 3.8 Generator v2 (verified local LLM)
- Gemma 4 E4B via Ollama, temperature 0, reasoning turned off
- Output JSON: risk level, enforceability label, up to 6 risks, recommended action; every risk cites retrieved section IDs + a verbatim evidence quote
- Three refusal layers: (1) retrieval gate (map section present, or FAISS and BM25 agree; why 1/61 vs 2/70 needs no tuning), (2) model refusal when the excerpts don't govern the clause, (3) grounding check in code (citation retrieved? quote occurs in the cited text after normalising?)
- One repair retry for malformed JSON
- Suggested **Figure 3.2**: a small flowchart of the three refusal layers (draw it yourself in Word/draw.io)

### 3.9 Web application
- Flask; three-pane UI: documents, Document/Summary/Clause Review tabs, Insights (risk score, distribution, top issues, missing clauses)
- Risk score = round(100 × Σweight / (3n)), weights HIGH 3, MEDIUM 1, LOW 0; level ≥60 High, ≥30 Medium
- "Analyse with v2" per clause (because the local model takes ~30 s per clause)
- MCP server exposing analyze_contract, lookup_statute_section, list_clause_types
- **Figures 3.3, 3.4:** take your own screenshots of the app (Document tab with highlights; a v2 result)

### 3.10 Implementation details
- Python, Flask, scikit-learn, transformers, FAISS, rank-bm25, Ollama; tests (296 passing)
- Hardware: your laptop, CPU only

---

## Chapter 4 Data and Evaluation Method

### 4.1 Classifier training data
- 9,447 CUAD clauses normalised to 39 types + 251 hand-written Indian clauses for 8 types
- Stratified 80/20 split, seed 42 → 7,758 train / 1,940 held-out, reused for every model

### 4.2 Court-ruled evaluation set
- **Figure 4.1:** `fig_gold_set.png`
- How you built it: Indian Kanoon judgments where the court quotes the clause verbatim and itself applies a named section
- 36 clauses; outcomes 19 enforced / 11 not enforced / 6 read down
- Courts: Supreme Court 4, six High Courts 32; 29 of 36 from 2024 or later
- 93 judgments used anywhere in training/curation excluded (no leakage)
- Scope: in scope 25 / mixed 4 / out of scope 7 (definitions); retrieval scored on the 29 in-scope + mixed rows
- Suggested **Table 4.1**: two or three example rows (clause excerpt, section applied, outcome)

### 4.3 Real-contract test set (new, from 21 Dec)
- 17 public Indian contracts (purchase/sale terms, NDA, employment, freelancer, leases, EPC model)
- Used for robustness and speed, not accuracy (no gold labels)

### 4.4 Metrics (define each with a formula or one-line definition)
- Hit@k, MRR, citation precision vs court, unsupported citations, false refusal (in scope), out-of-scope refusal, outcome agreement, type accuracy, macro-F1, weighted-F1, latency
- Wilson 95% intervals: why (small n; one row moves a rate by 3–14 points)

### 4.5 Threats to validity (important; examiners like it)
- Fixes found on the same 36 rows they're scored on → optimistic post-fix numbers
- Mitigation: every fix is a general rule; re-measured on separate labelled data
- Small n; no held-out retrieval set yet; blind human review of 60 outputs planned

---

## Chapter 5 Results and Discussion

### 5.1 Circular vs court-ruled ground truth
- Old: 100% Hit@5 (BM25 alone 23%) on self-written expected sections
- Court-ruled: 55% Hit@5 (95% CI 38–72%)
- Discuss why the gap exists (same author wrote map and answers)

### 5.2 Retrieval error analysis
- **Table 5.1** (rows exactly as the paper, but caption in your words):

  | Stage | Hit@1 | Hit@3 | Hit@5 | MRR | Type acc. |
  |---|---|---|---|---|---|
  | Baseline | .31 | .52 | .55 | .40 | .35 |
  | + Bug fixes | .34 | .62 | .76 | .49 | .55 |
  | + Keyword rules | .38 | .76 | .97 | .59 | .68 |
  | + Map ranked first | .76 | .93 | .97 | .82 | .68 |

- **Figure 5.1:** `fig_retrieval_progression.png`
- Diagnosis: with the court's type substituted, the map alone hits 24 of 29 → classifier is the bottleneck
- Four bugs (a)–(d): boilerplate filter on body text (7 of 29 clauses untyped); guaranteed sections could lose their place; no liquidated-damages rule (matched PaymentTerms on "shall pay"); Jurisdiction mapped to nothing (S.28)
- Keyword precedence: Arbitration typed as Termination ("breach, termination or invalidity") → Arbitration and Novation first
- Hubness: after fixes Hit@1 only 38%; S.28 ranked first for 15 of 29; S.28 ~530 words (5× median); top FAISS for 9 rows, top BM25 for 10; RRF 2/61 beats the map's 1/61 → map-first raised Hit@1 to 76% (CI 58–88%), MRR 0.59 → 0.82, no new parameter
- Generalisation check: cascade on its own labelled data: CUAD 72.7% → 84.1%; Indian 73.3% → 96.4%; untyped clauses 2,046 → 898 (in-distribution, so optimistic, but no regression)

### 5.3 v1 vs v2
- **Table 5.2** (from the paper's Table 2): citation precision 22% vs 69%; unsupported 0% vs 0%; OOS refused 0% vs 43% (3 of 7); in-scope false refusal 0% vs 28% (7 of 25; CI 14–48%); answered 36 vs 24; outcome agreement – vs 41% (7/17; CI 22–64%); median latency 0.2 s vs 34 s; cost 0 vs 0 (local)
- **Figure 5.2:** `fig_v1_vs_v2.png`
- Discuss the trade-off: selectivity and grounding vs false refusals and latency; why outcome agreement is weak (no case law)

### 5.4 Making the small model usable (v2 development)
- **Table 5.3** + **Figure 5.3** (`fig_v2_development.png`): Initial 18 invalid, 4 answered, 92% false ref., 71% OOS ref., 63%* precision → Reasoning off 0/11/72%/57%/40% → Long quotes kept 0/22/40%/29%/44% → Retrieval fixes 0/24/28%/43%/69%
- Hidden reasoning used the 1,024-token budget (210 s per clause); grounding dropped 47 of 69 risks, 44 for over-long but genuine quotes
- Key point to make in your words: v2 improved most from better retrieval, not from prompt changes
- Retrieval gate never fired: RRF top score 0.028 (in scope) vs 0.032 (OOS), not a usable confidence signal

### 5.5 Classifier results
- **Table 5.4** leak: leaky (self-match) 78.8% / weighted-F1 0.783 → leave-one-out 42.9%, macro-F1 0.352, weighted-F1 0.540 (212 scraped clauses, 12 classes)
- **Table 5.5** + **Figure 5.4** (`fig_classifier_comparison.png`): TF-IDF + LR 82.5% / 0.740 / 0.824 vs InLegalBERT fine-tuned 85.6% / 0.708 / 0.847 (1,940 clauses, 47 classes)
- InLegalBERT setup: 4 epochs, lr 2×10⁻⁵, batch 16, 256 tokens, 28 min on a Colab T4; zero F1 on 5 rare classes incl. DPDP (TF-IDF: 1)
- Why you kept TF-IDF in production (macro-F1, rare Indian classes, speed)

### 5.6 Testing on real contracts (new; your own result, not in the paper)
- 17 public Indian contracts; before fixes 2 of the first 3 were wrongly rejected as "not a contract" (CV signals: emails, phone numbers, year ranges, "experience"/"education") → gate fix → 17 of 17 analysed
- Speed fixes: PDF read once instead of twice; reference embeddings cached on disk → Siemens 167 s → 38 s, RBS 194 s → 71 s
- Suggested **Table 5.6** from `demo_contracts/README.md`: contract type, time, clauses, % unknown (range 7%–60%; NDA 19 clauses in 5 s; NITI EPC model 989 clauses in 310 s)
- v2 on a real NDA clause: 2 grounded risks, 0 dropped, 0 citations outside the evidence; ~31 s warm, ~4 min cold
- Observed mislabels (Notices → PaymentTerms, severability → Jurisdiction) consistent with the 42.9% real-world accuracy
- Fixes left the paper's numbers unchanged (re-checked: Hit@1 .759, Hit@5 .966, MRR .823, type acc .677)

### 5.7 Discussion
- Ground truth decides the result
- Fusion assumes independent errors (RRF + shared bias)
- Refusal not calibrated; statute text isn't the whole law (case law)

---

## Chapter 6 Conclusion and Future Work

### 6.1 Conclusion
- Restate the objectives and say how each was met (one short paragraph each)

### 6.2 Limitations
- 36-row set reused for fixes; no held-out retrieval set
- No case law; refusal not calibrated; 28% false refusals
- Real-world classifier accuracy 42.9%; v2 latency ~30 s per clause on CPU

### 6.3 Future work
- Held-out court-ruled retrieval set; blind human review (60 outputs prepared, `review_blind.csv`)
- Calibrated scope classifier; add A&C Act S.34, Specific Relief Act 1963, Consumer Protection Act 2019; add case law
- Length-normalised embeddings or chunking long sections (hubness)
- Verify the 50 Label Studio pre-labels / finish annotation; faster v2 (GPU or batching)

---

## Annexure (optional)
- A1: full clause taxonomy (47 types with risk levels)
- A2: v2 prompt and JSON schema (from `pipeline/llm_generator.py`)
- A3: the 36 gold-set rows (clause excerpt, court, section, outcome) from `data/eval/kanoon_gold.csv`
- A4: plagiarism report, AI-use undertaking (where the template puts them)

## References (number in order of first citation in your text)
Keys in `paper/references.bib`: ica1872, cuad2021, legalbert2020, devlin2019bert, inlegalbert2023,
bm252009, faiss2019, rrf2009, radovanovic2010hubs, lewis2020rag, indiankanoon, gemma4, ollama.
Add: the Arbitration and Conciliation Act 1996, the IT Act 2000, Flask and scikit-learn if you cite them.
Copy the details (authors, venue, year, pages) from the .bib file and format them in the thesis style.

---

## Writing schedule

| Date | Write | Then |
|---|---|---|
| 21–22 Dec | Ch 1, Ch 2 | Send me for fact check |
| 23–24 Dec | Ch 3 (longest) | Fact check |
| 24–25 Dec | Ch 4, Ch 5 | Fact check |
| 26 Dec | Ch 6, Abstract, Nomenclature, Publications | Draft to Ma'am; start plagiarism check |
| 27–28 Dec | Ma'am's changes; update Index and Lists of Figures/Tables | |
| 29–30 Dec | Undertaking, consent form, Google Form | Submit by 30 Dec |

## Numbers sheet (where each number comes from)

| Numbers | Source file |
|---|---|
| Hit@k, MRR, type accuracy, citation precision, refusals, latency, outcome agreement | `evaluation/results/compare/v1_template.json`, `v2_gemma4_e4b.json` |
| Retrieval progression table, v2 development table, CIs, gold-set counts | `paper/body.tex` (Tables 1–5) |
| Classifier benchmark and leak fix | `README.md` → "Classifier — three separate evaluations" |
| Real-contract test | `demo_contracts/README.md` |
| Figures | `docs/thesis_figures/*.png` (regenerate with `make_figures.py`) |
