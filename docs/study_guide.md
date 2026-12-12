# Study Guide: Legal Contract Analyzer

Everything in the paper, the slides and the code, explained so you can say it in your own words.
Read it in order once, then use sections 9 and 10 for revision before the final presentation.

1. [The project in 30 seconds](#1-the-project-in-30-seconds)
2. [Full forms](#2-full-forms)
3. [The Indian law you need](#3-the-indian-law-you-need)
4. [The pipeline, step by step](#4-the-pipeline-step-by-step)
5. [v2: the verified LLM generator](#5-v2-the-verified-llm-generator)
6. [How we evaluate: every metric explained](#6-how-we-evaluate-every-metric-explained)
7. [What we found and fixed](#7-what-we-found-and-fixed)
8. [Every number, with what it means](#8-every-number-with-what-it-means)
9. [Nuances: the "why" behind each choice](#9-nuances-the-why-behind-each-choice)
10. [Likely panel questions, with answers](#10-likely-panel-questions-with-answers)

---

## 1. The project in 30 seconds

> Small Indian businesses sign contracts without a lawyer. Our system reads a contract, splits it into
> clauses, decides what kind of clause each one is, finds the section of Indian law that governs it, and
> explains the risk. It has two ways to explain: fixed templates (v1), or a small AI model running on the
> laptop (v2) whose every citation and quote is checked by code, so it cannot invent law. We tested it
> against what Indian courts actually decided about real clauses, which showed our earlier "100%" score
> was measured against our own assumptions. Fixing what that test exposed took the right law section to
> first place in 76% of cases, up from 31%.

**One-line version:** a contract-risk tool for Indian law that cites the governing statute, checks its own
citations, and is evaluated against court decisions.

---

## 2. Full forms

### AI, retrieval and models

| Term | Full form | What it means here |
|---|---|---|
| AI | Artificial Intelligence | Software that does tasks needing judgement. |
| ML | Machine Learning | Learning patterns from examples instead of writing rules. |
| NLP | Natural Language Processing | Computers working with human language (our contracts). |
| IR | Information Retrieval | Finding the most relevant documents for a query (finding law sections). |
| LLM | Large Language Model | A model trained on huge text that can write answers (Gemma 4 here). |
| RAG | Retrieval-Augmented Generation | First retrieve relevant text, then let the LLM write using only that text. |
| TF-IDF | Term Frequency - Inverse Document Frequency | Turns text into numbers: words frequent in this clause but rare overall get high weight. |
| LR | Logistic Regression | A simple classifier that turns TF-IDF numbers into a probability for each clause type. |
| BERT | Bidirectional Encoder Representations from Transformers | A language model that reads a sentence in both directions to understand words in context. |
| InLegalBERT | (BERT pretrained on Indian legal text) | BERT further trained on about 5.4 million Indian court documents (Paul et al., 2023). |
| Embedding | (no full form) | A list of numbers that represents the meaning of a text; similar meanings give nearby vectors. |
| FAISS | Facebook AI Similarity Search | A library that quickly finds the embeddings closest to a query embedding ("dense" or semantic search). |
| BM25 | Best Matching 25 (Okapi BM25) | Classic keyword search scoring: rewards shared rare words, adjusts for document length ("lexical" search). |
| RRF | Reciprocal Rank Fusion | A way to merge several ranked lists into one; formula in section 4. |
| KG | Knowledge Graph | Structured facts; our "statute map" (clause type → law sections) is our KG layer. |
| Gemma 4 E4B | (Google's open model, "E4B" variant) | A small Gemma 4 model, about 4 billion effective parameters, small enough for a laptop. |
| Ollama | (product name) | Free software that runs LLMs on your own computer. |
| JSON | JavaScript Object Notation | A strict text format for structured data; v2 must answer in JSON so code can check it. |
| MCP | Model Context Protocol | A standard way to expose tools to AI assistants; our MCP server exposes the analyser as tools. |
| API | Application Programming Interface | A way for programs to call each other. |
| OCR | Optical Character Recognition | Reading text from scanned images (Tesseract, for scanned PDFs). |
| GPU / CPU | Graphics / Central Processing Unit | GPUs train neural networks fast; InLegalBERT was fine-tuned on a free Colab T4 GPU. |
| Flask | (Python web framework) | Runs our web app (upload contract, see report). |

### Evaluation and statistics

| Term | Full form | What it means here |
|---|---|---|
| Hit@k | Hit at k | Was any correct law section among the top k results? (Hit@1, Hit@3, Hit@5) |
| MRR | Mean Reciprocal Rank | Average of 1/rank of the first correct section; rewards ranking it high. |
| F1 | F1 score | Balance of precision and recall (their harmonic mean). |
| Macro-F1 | | F1 averaged over classes equally: rare classes count as much as common ones. |
| Weighted-F1 | | F1 averaged by class size: common classes dominate. |
| CI | Confidence Interval | A range the true value probably lies in; we use Wilson 95% intervals. |
| LOO | Leave-One-Out | When scoring an item, remove it from the reference pool so it cannot match itself. |
| OOS | Out Of Scope | Clauses whose governing law is not in our index. |
| Gold set | | Hand-checked ground truth: our 36 court-ruled clauses. |
| Held-out set | | Data kept aside and never used for training or tuning, used only to test. |

### Law, data and organisations

| Term | Full form | What it means here |
|---|---|---|
| ICA | Indian Contract Act, 1872 | The main contract law; 192 of its sections are in our index. |
| A&C Act | Arbitration and Conciliation Act, 1996 | Arbitration law (S.8, S.11 indexed). |
| IT Act | Information Technology Act, 2000 | S.43A (data protection compensation), S.79 (intermediaries) indexed. |
| SRA | Specific Relief Act, 1963 | Court orders to perform a contract; not yet indexed. |
| DPDP | Digital Personal Data Protection Act, 2023 | India's data-protection law; one of our 47 clause types. |
| GST | Goods and Services Tax | Indirect tax; a clause type. |
| CUAD | Contract Understanding Atticus Dataset | 13,000+ expert labels on US contracts; our main classifier training data (9,447 clauses used). |
| SME / MSME | Small and Medium Enterprises / Micro, Small and Medium Enterprises | Our target users. |
| NDA | Non-Disclosure Agreement | A confidentiality contract. |
| MSA | Master Service Agreement | Our demo contract type. |
| LD | Liquidated Damages | A fixed sum agreed in advance for a breach (for example, per day of delay). |
| SC / HC | Supreme Court / High Court | Sources of our gold-set judgments. |
| IEEE | Institute of Electrical and Electronics Engineers | Publishes our paper's template and many conferences (IEEE Xplore). |
| ACM | Association for Computing Machinery | Publishes ICAIL proceedings. |
| Scopus | (Elsevier's citation database) | Indexing that universities count; IEEE Xplore proceedings are normally indexed. |
| ICAIL | International Conference on Artificial Intelligence and Law | The main AI and law conference. |

---

## 3. The Indian law you need

You will be asked "what does Section X say?" Learn these in one line each.

| Section | Plain meaning | Clause types it governs |
|---|---|---|
| **ICA S.27** | An agreement that stops someone carrying on a trade or profession is void (exception: sale of goodwill). Restraints that only apply *during* a contract are usually allowed. | Non-compete, non-solicit, exclusivity |
| **ICA S.28** | An agreement that absolutely stops a party from going to court, or shortens the time to sue, is void. Exceptions: arbitration agreements; choosing one of several competent courts (exclusive jurisdiction) is allowed. | Arbitration, jurisdiction |
| **ICA S.55** | If time was essential and a party misses the date, the other party may treat the contract as voidable and claim compensation. | Payment terms, delivery dates |
| **ICA S.56** | An agreement to do something impossible, or that becomes impossible or unlawful, is void (frustration). | Force majeure |
| **ICA S.62** | If parties agree to replace, cancel or alter a contract, the original need not be performed (novation). | Entire-agreement, supersession, renewal |
| **ICA S.73** | The party who suffers from a breach can claim compensation for loss that naturally arises from it. | Termination, liability caps, breach |
| **ICA S.74** | If a contract names a sum for breach, the court awards only *reasonable* compensation up to that sum. | Liquidated damages, penalties |
| **ICA S.124 / S.125** | S.124 defines a contract of indemnity (promise to save another from loss); S.125 gives the indemnity-holder's rights when sued. | Indemnification |
| **A&C Act S.8** | A court must send parties to arbitration if there is an arbitration agreement. | Arbitration |
| **A&C Act S.11** | How arbitrators are appointed, including by the court if parties cannot agree. | Arbitration |
| **A&C Act S.34** | How an arbitral award can be set aside. Not in our index (why some rows are out of scope). | |
| **IT Act S.43A** | Compensation if a company holding sensitive personal data protects it negligently. | Data protection |
| **IT Act S.79** | Safe harbour for intermediaries. | Data protection |

**Example from our gold set (KAN-001, Supreme Court, 2026):** a clause made the developer pay Rs 1,00,000 per
MW per day of delay. The court applied **S.74**, treated the sum as a ceiling, and allowed only reasonable
compensation, so the clause was **partly enforceable**.

---

## 4. The pipeline, step by step

```
Contract (PDF/TXT) → Segmenter → Classifier → Retriever → Generator (v1 or v2) → Risk report
```

### Step 1: Segmenter
Splits the contract into clauses at numbered or capitalised headings ("17.2 Arbitration", "TERMINATION").
Each clause keeps its heading.

### Step 2: Classifier (three stages, each a fallback for the one before)
1. **TF-IDF + Logistic Regression.** Accepted only if its confidence is at least 0.30, and for some types only
   if the clause actually contains supporting words (for example, "indemnify" for Indemnification).
2. **Keyword rules.** Patterns per clause type. If two types match equally, the rule listed first wins
   (that ordering mattered; see section 7).
3. **InLegalBERT similarity.** Embed the clause and pick the type of the most similar reference clause
   (cosine similarity).

Clauses whose *heading* says they are boilerplate (recitals, parties, execution) are left as "Unknown".

### Step 3: Retriever (three layers merged)
The knowledge base is **196 sections**: 192 from the Indian Contract Act, plus A&C Act S.8 and S.11, plus
IT Act S.43A and S.79.

1. **Statute map** (curated, the knowledge-graph layer): clause type → sections.
   Examples: NonCompete → S.27, LiquidatedDamages → S.74, Novation → S.62, Jurisdiction → S.28.
2. **FAISS** (dense / semantic): nearest sections by InLegalBERT embedding.
3. **BM25** (lexical / keyword): sections sharing rare words with the clause.

**Reciprocal Rank Fusion** merges the lists:

```
RRF(section) = sum over lists of  1 / (60 + rank in that list)
```

k = 60 is the standard constant from the original RRF paper. A section ranked 1st in one list gets
1/61 ≈ 0.0164; ranked 1st in two lists it gets 2/61 ≈ 0.0328. **Statute-map sections are always kept and
ranked first**; FAISS and BM25 fill the remaining places. The top 5 are returned.

### Step 4: Generator
- **v1 (template):** a fixed explanation and action per clause type, citing all 5 retrieved sections.
  Instant (0.2 s), never refuses, no AI model.
- **v2 (verified LLM):** see the next section.

### Step 5: Report
A Flask web app shows each clause, its type, a HIGH / MEDIUM / LOW risk badge, the cited sections with
explanations, a recommended action and a legal disclaimer. The same pipeline is also exposed through an
MCP server as three tools (analyse a contract, look up a section, list clause types).

---

## 5. v2: the verified LLM generator

**Idea:** let a small LLM write a better, clause-specific analysis, but never trust it blindly. Code checks
everything it says against the retrieved law text.

**What the LLM must return (JSON):** a status (answered or refused), a risk level, an enforceability label
(likely unenforceable / partly enforceable / likely enforceable / unclear), up to 6 risks, and a recommended
action. Each risk must have a **citation** (a retrieved section ID such as ICA_S27) and an **evidence quote**
copied word for word from that section.

**Three refusal layers:**
1. **Retrieval gate (before calling the model):** refuse unless the statute map supplied a section, or
   FAISS and BM25 agree on the top section. The cut-off (1.5/61) sits between one list's maximum (1/61) and
   two lists' minimum (2/70), so it needs no tuning.
2. **Model refusal:** the prompt tells the model to refuse if the sections do not govern the clause.
3. **Grounding check (after the model, in code):** drop any risk that cites a section we did not retrieve,
   or whose quote is not found in the cited section (after normalising case, spaces and quote marks).
   If no risk survives, the clause is refused.

If the JSON is malformed, the model gets **one repair retry**; if it fails again, the clause is refused.

**Why local (Ollama + Gemma 4 E4B):** contracts are confidential, so nothing leaves the laptop, and the cost is
Rs 0. Temperature 0 makes answers repeatable.

**Three fixes that made the small model usable (no prompt change):**
1. Gemma 4 produces hidden "thinking" tokens by default. They used up the whole 1,024-token budget, so the
   JSON was cut off (18 invalid outputs, 210 s per clause). Setting `reasoning_effort: "none"` fixed it:
   0 invalid outputs, 24 s per clause.
2. One badly formed risk used to throw away the whole answer. Now only that risk is dropped by the
   grounding check.
3. Quotes over 25 words were dropped even when genuine. Now they are counted but kept (they are still
   checked word for word). Answered clauses doubled (11 → 22).

---

## 6. How we evaluate: every metric explained

### The court-ruled gold set
**36 contract clauses** that Indian judgments quote **word for word**, where **the court itself applied a named
section**. For each we recorded the sections applied, the outcome and the holding.

- Courts: Supreme Court 4, six High Courts 32. 29 of 36 judgments are from 2024 or later.
- Outcomes: 19 enforced, 11 not enforced, 6 read down (partly enforceable).
- The 93 judgments already used in training were excluded.
- **Scope** (computed automatically): **in** = every section the court applied is in our index (25);
  **mixed** = some are (4); **out** = none are (7). Retrieval is scored on in + mixed (29). Out-of-scope rows
  test whether the system knows to decline.

**Why it matters:** the old retrieval test used "expected sections" written by the same person who wrote the
statute map, so it was **circular** (it checked the map against itself). Court decisions are independent.

### Retrieval metrics
- **Hit@k:** fraction of clauses where a court-applied section is in the top k.
  *Example:* the right section is 3rd → Hit@1 = no, Hit@3 = yes, Hit@5 = yes.
- **MRR:** average of 1/(rank of the first correct section). Rank 1 → 1.0, rank 2 → 0.5, rank 3 → 0.33,
  not found → 0. MRR rewards ranking the right answer high, not just including it.
- **Type accuracy:** fraction of clauses whose predicted clause type matches the gold type.

### Generator metrics
- **Citation precision vs court:** of the sections a system cites, what share did the court actually apply?
- **Unsupported citations:** citations of sections that were never retrieved (would mean invented law). Both v1 and v2: 0%.
- **False refusal (in scope):** refusing a clause we *could* answer. Lower is better.
- **Out-of-scope refusal:** refusing a clause whose law we don't have. Higher is better.
- **Outcome agreement:** does v2's enforceability label match the court's outcome, on clauses where v2 committed to a label?
- **Latency:** time per clause (median, p50).

### Classifier metrics
- **Accuracy:** share of correct predictions overall.
- **Macro-F1 vs weighted-F1:** macro treats all 47 classes equally, so it exposes failure on rare classes;
  weighted follows class size. InLegalBERT won weighted-F1 but lost macro-F1, because it scored 0 on 5 rare classes.

### Statistics
- **Wilson 95% confidence interval:** with only 25 to 29 rows, one clause moves a rate by 3 to 14 points. The
  interval shows the plausible range. Example: Hit@1 = 76%, CI 58 to 88%.
- **Data leakage:** test information leaking into what the system sees. Our case: the embedding stage could
  match a clause to *itself*. Fixed with leave-one-out.
- **Overfitting to the test set:** if you fix bugs by looking at test rows, the score on those rows becomes
  optimistic. We reduced this risk (section 9).

---

## 7. What we found and fixed

### Finding 1: the old 100% was circular
Same retriever: **100% Hit@5** on the self-written answer key, **55%** on the court-ruled set.

### Finding 2: the classifier, not the search, was the bottleneck
When we gave the retriever the court's own clause type, the statute map alone would hit 24 of 29. So wrong
clause types caused most misses. Four bugs:

1. **Boilerplate filter read the whole clause.** Words like "parties" or "execution" anywhere in the text
   marked a clause as boilerplate, so 7 of 29 real clauses (force majeure, arbitration, indemnity) became
   "Unknown". Fix: check only the heading.
2. **"Guaranteed" statute-map sections could drop out** of the top 5 after fusion. Fix: always keep them.
3. **No liquidated-damages rule**, so LD clauses matched PaymentTerms on "shall pay". Fix: an LD rule, placed first.
4. **Jurisdiction mapped to no section**, though S.28 governs it. Fix: Jurisdiction → S.28.

Then keyword precedence: arbitration clauses say "disputes about breach, **termination** or invalidity", so they
were typed as Termination. Fix: Arbitration and a new **Novation** type (→ S.62) checked first; new rules for
exclusivity, "at an end" termination wording and "per week of delay" LD wording.

### Finding 3: hubness in rank fusion
After those fixes, Hit@5 was 97% but Hit@1 only 38%. **ICA S.28 was ranked first for 15 of 29 clauses.**
S.28 is about 530 words (five times a typical section) and shares words with most dispute clauses, so it was
the top FAISS result for 9 clauses and the top BM25 result for 10. When both lists rank it first, RRF gives
it 2/61, which beats the statute map's correct section at 1/61.

**Hubness** = some items being "near" almost every query in high-dimensional search (Radovanović et al., 2010).
RRF assumes the lists make *independent* errors; here both shared the same bias.

**Fix:** rank statute-map sections first. It's a design rule with no number to tune. Hit@1 went from 38% to 76%.

### Finding 4 (Mid Eval-1): self-match leak in the classifier evaluation
The embedding stage's reference pool contained the clause being scored, so a clause could match itself
(similarity 1.0). Accuracy dropped from an inflated 78.8% to a corrected 42.9% with leave-one-out.

### Finding 5: the scraped "real-world" set is mostly not contract text
Pre-labelling 50 of the 212 Label Studio tasks suggested only 6 are usable verbatim contract clauses; 38 are
judges' sentences and 6 are cut off. *This is a pre-label, still to be verified by you.* It explains why the
42.9% "real-world" figure is weak evidence, and why the court-ruled set replaced it.

---

## 8. Every number, with what it means

### Retrieval on the court-ruled set (29 clauses)

| Stage | Hit@1 | Hit@3 | Hit@5 | MRR | Type acc. |
|---|---|---|---|---|---|
| Baseline | 31% | 52% | 55% | 0.40 | 35% |
| + bug fixes | 34% | 62% | 76% | 0.49 | 55% |
| + keyword rules | 38% | 76% | 97% | 0.59 | 68% |
| + map ranked first | **76%** | **93%** | **97%** | **0.82** | 68% |

### v1 vs v2 (36 clauses)

| Metric | v1 template | v2 verified LLM |
|---|---|---|
| Citations matching the court | 22% | **69%** |
| Citations outside retrieved evidence | 0% | 0% |
| Out-of-scope refused (of 7) | 0% | **43%** (3) |
| In-scope wrongly refused (of 25) | **0%** | 28% (7) |
| Clauses answered (of 36) | 36 | 24 |
| Enforceability agrees with court | n/a | 41% (7 of 17) |
| Median time per clause | **0.2 s** | 34 s |
| Cost | Rs 0 | Rs 0 (local) |

### v2 development

| Change | Invalid outputs | Answered | Wrongly refused | OOS refused | Citation precision |
|---|---|---|---|---|---|
| Initial | 18 | 4 | 92% | 71% | 63% (6 clauses only) |
| Reasoning off | 0 | 11 | 72% | 57% | 40% |
| Long quotes kept | 0 | 22 | 40% | 29% | 44% |
| Retrieval fixes | 0 | 24 | 28% | 43% | 69% |

The initial 71% out-of-scope refusal was not good: it refused almost everything, including 92% of in-scope clauses.

### Classifier

| Result | Number |
|---|---|
| Training data | 9,447 CUAD + 251 Indian = 9,698 clauses, 47 types |
| Split | 7,758 train / 1,940 test (80/20, seed 42) |
| TF-IDF + LR on held-out test | 82.5% accuracy, macro-F1 0.740, weighted-F1 0.824 |
| InLegalBERT fine-tuned (4 epochs, Colab T4, 28 min) | 85.6% accuracy, macro-F1 0.708, weighted-F1 0.847 |
| InLegalBERT failures | 0 F1 on 5 rare classes, including DPDP |
| Leak fix (212 scraped clauses, 12 classes) | 78.8% inflated → 42.9% corrected |
| Generalisation check after our fixes | CUAD 72.7% → 84.1%; Indian 73.3% → 96.4% |

### Confidence intervals (Wilson 95%)

| Rate | Value | Interval |
|---|---|---|
| Hit@5, baseline | 55% | 38 to 72% |
| Hit@1, final | 76% | 58 to 88% |
| v2 false refusal | 28% | 14 to 48% |
| v2 outcome agreement | 41% | 22 to 64% |

### Engineering
- 275 automated tests pass.
- RRF k = 60; top 5 sections per clause; quote cap 25 words (counted, not enforced).

---

## 9. Nuances: the "why" behind each choice

- **Why a statute map at all, if we have FAISS and BM25?** For a fixed, well-known law, a curated map is
  more reliable than learned search: with the correct clause type it alone hits 24 of 29. FAISS and BM25 add
  recall for clauses the map doesn't cover.
- **Why rank the map first instead of giving it a weight of 2 or 3?** Any weight chosen by looking at 29
  rows would be fitted to the test set. "Map first" follows from the design and has nothing to tune.
- **Why keep v1 if v2 is better?** v1 is instant, deterministic and never refuses; good for a first pass over
  a whole contract. v2 is for when the citation must be right.
- **Why TF-IDF in production, not InLegalBERT?** InLegalBERT is 3 points more accurate overall but scores
  zero on 5 rare classes including DPDP. A tool that silently fails on data-protection clauses is worse.
- **Why does Hit@5 differ so much from Hit@1?** Hit@5 asks "is it somewhere in the top 5?"; Hit@1 asks
  "is it first?". The fix for S.28 left Hit@5 at 97% but moved Hit@1 from 38% to 76%.
- **Why is v2's outcome agreement only 41%?** Whether a clause is enforceable often depends on case law
  (for example, how courts read S.74). Our index has statute text only.
- **Why can v2 refuse good clauses?** Refusing is safer than guessing. The retrieval score is the same for
  in-scope and out-of-scope clauses (0.028 vs 0.032), so it cannot be a confidence signal; refusal currently
  rests on the model and the grounding check.
- **Did we tune on the test set?** The bugs were found on it, so the gains are somewhat optimistic. We
  limited this: every fix is a general rule, one row (KAN-034) was left unfixed because "fixing" it would
  contradict the court, and classifier accuracy on separate training data also rose (no regression).
- **Why not use a big cloud LLM?** Confidentiality, cost, and the result that retrieval quality, not model
  size, was the limiting factor (v2 improved from 44% to 69% citation precision with no model or prompt change).

---

## 10. Likely panel questions, with answers

**Q: What problem does your project solve?**
SMEs sign contracts without legal review. We flag risky clauses and cite the Indian section that governs them, with a disclaimer that it is a first-pass screen, not legal advice.

**Q: What is RAG, and how is yours different?**
Retrieval-Augmented Generation: retrieve relevant text, then generate from it. Ours adds a curated statute map to retrieval and checks the model's citations and quotes in code, refusing when they fail.

**Q: How do you stop the LLM from hallucinating?**
Every risk must cite a retrieved section and quote it word for word; code drops anything else. Result: 0% citations outside the retrieved evidence.

**Q: Explain RRF with numbers.**
Each list gives 1/(60 + rank). Rank 1 in one list = 1/61; rank 1 in two lists = 2/61. Scores are added across lists and sorted.

**Q: What is hubness and how did you fix it?**
One long section (S.28) appeared near the top for most queries in both FAISS and BM25, outvoting the correct statute-map section in RRF. We rank statute-map sections first.

**Q: Why did your earlier 100% drop to 55%?**
The earlier test used expected sections written by the same person as the statute map, so it was circular. The new test uses sections that courts actually applied.

**Q: Isn't 36 clauses too small?**
Yes, which is why we report confidence intervals. A larger held-out court-ruled set is the next step.

**Q: Did you overfit to your test set?**
The fixes were found on it, so we kept them as general rules, left one row unfixed on purpose, and checked that classifier accuracy on separate data rose (CUAD 72.7% → 84.1%).

**Q: Why InLegalBERT, and why not use it in production?**
It is BERT pretrained on Indian legal text. Fine-tuned, it is more accurate overall but scores 0 on 5 rare classes, including DPDP, so TF-IDF stays in production.

**Q: Difference between macro-F1 and weighted-F1?**
Macro averages all classes equally (shows rare-class failures); weighted averages by class size (dominated by common classes).

**Q: What is MRR?**
The average of 1/rank of the first correct answer. Ours went from 0.40 to 0.82.

**Q: Why a small local model?**
Contracts stay on the machine, it costs nothing, and our results show retrieval quality mattered more than model size.

**Q: What was the data-leakage bug?**
The embedding fallback's reference pool included the clause being scored, so it matched itself. Leave-one-out fixed it: 78.8% → 42.9%.

**Q: What does "out of scope" mean?**
The court applied a law not in our 196-section index (for example, A&C Act S.34 or the Specific Relief Act). A good system should decline these; v2 declines 43%, v1 none.

**Q: What is S.27 / S.74 / S.28?** (see section 3)
S.27: restraint of trade is void. S.74: only reasonable compensation up to the agreed sum. S.28: agreements barring access to courts are void, but arbitration and exclusive-jurisdiction clauses are allowed.

**Q: What are the limitations?**
Small test set; fixes found on it; refusal not calibrated; statute text without case law; the Label Studio annotations are not completed, and the blind human review of 60 outputs is planned.

**Q: What is next?**
Blind human review of v2's outputs, a held-out court-ruled retrieval set, indexing more Acts (A&C S.34, Specific Relief Act), a v1/v2 switch in the web app for a full demo, and paper submission.

**Q: What is MCP and why did you build it?**
Model Context Protocol: a standard way for AI assistants to call tools. Our server lets an assistant such as Claude call the analyser directly.

**Q: Has a small-business owner or a lawyer used it?**
Not yet. All results are automatic metrics against court decisions; no user study or lawyer review has been done. Lawyer feedback is listed as future work (slide 18). Say this directly rather than implying user testing.

**Q: How good is the segmenter?**
It has unit tests but no accuracy metric. The gold set feeds clauses in directly, so segmentation errors are not part of any reported number. Segmentation of real PDFs (numbering styles, scanned pages) is an untested risk.

**Q: If the statute map does most of the work, what does FAISS add?**
Measured on the court-ruled set (v1, 29 rows): without FAISS (statute map + BM25 only) Hit@1 is 69%, Hit@3 90%, Hit@5 93%, MRR 0.77; with FAISS it is 76%, 93%, 97%, 0.82. So FAISS adds two clauses at Hit@1 and one at Hit@5. Reproduce with `compare_analyzers.py run --analyzers v1 --no-embeddings`.

**Q: Why is a plain 12-month term clause rated high risk in the demo?**
Risk level is looked up per clause type in `models/risk_map.json` (ExpirationDate is HIGH), not judged from the clause text. It is a known simplification; per-clause risk scoring is future work.
