# Live Demo Script — Final Evaluation (4–5 Jan 2027)

15 minutes per student including discussion, so the demo gets **2–3 minutes** at slide 16. The earlier
Mid Evaluation-1 version of this script is in git history.

## The night before

```powershell
cd legal-contract-analyzer
git checkout master          # after PR #7 (and its fixes) is merged
venv\Scripts\Activate.ps1
pytest tests\ -q             # expect all tests to pass
ollama pull gemma4:e4b       # only if not already pulled
```

- Run the whole flow below once, end to end, on the laptop you will present from.
- Also run it once with a **real PDF contract**, not just the sample (checklist item).
- Slide 16 already has screenshots of the Document view and of a finished v2 analysis of clause 4.1,
  so the slide itself is your fallback if the live demo fails.
- Make sure InLegalBERT is cached (the first run downloads it). Without it FAISS is skipped and retrieval
  falls back to statute map + BM25; the app still works, but the numbers you quote are for the full retriever.

## 15 minutes before your slot

```powershell
ollama serve      # if it is not already running
curl -s http://localhost:11434/api/generate -d "{\"model\":\"gemma4:e4b\",\"prompt\":\"hi\",\"stream\":false,\"keep_alive\":\"30m\"}"
venv\Scripts\python app\main.py
```

Open http://127.0.0.1:5000, click **Try the sample contract**, open clause 4.1 and click **Analyse with v2**
once, so the model is loaded and the first live request is not the slow one. Keep
http://127.0.0.1:5000/health open in a tab as a quick "is it alive" check.

## During the demo (slide 16)

1. **Upload (10 s).** "This is a sample Master Service Agreement; the same works for an uploaded PDF or TXT."
   Click **Try the sample contract**.
2. **Document view (30 s).** Each clause is highlighted by risk and tagged with its type. Point at 4.1
   Non-Compete (high) and 5.2 Liability Cap.
3. **Insights panel (20 s).** Overall risk score, clause distribution, top issues, missing clauses.
   Say once that the score is a heuristic, not a legal judgement (the panel says so too).
4. **Clause Review on 4.1 (30 s).** Retrieved sections (ICA S.27 first, from the statute map), the v1
   explanation and recommended action.
5. **v2 on 4.1 (about 30 s while it runs).** Click **Analyse with v2**. While it runs, say: "The model can only
   cite sections we retrieved, and every quote is checked word for word in code; otherwise the risk is dropped
   or the clause is refused." When it finishes, point at the **Verbatim from ICA_S27 (checked in code)** box.
6. **Back to the slides** for limitations (slide 17).

## If something breaks

- **v2 is slow or errors:** Ollama is not running or the model is cold. Don't wait in silence: say what v2
  would show and point at the second screenshot on slide 16.
- **Server won't start:** something else is on port 5000. Close it and start the app again.
- **First analysis is slow (cold InLegalBERT load):** narrate the pipeline while it loads.

## Questions the demo invites

- *"Why is a plain 12-month term clause the top issue?"* Risk level comes from the clause type's entry in
  `models/risk_map.json` (ExpirationDate is mapped to HIGH), not from reading the clause itself. Say so
  plainly; per-clause risk scoring is future work.
- *"What if the contract has no numbered headings?"* The segmenter falls back to paragraph splits.
- *"Does the contract leave the machine?"* No: v1 needs no LLM and v2 runs on local Ollama.
