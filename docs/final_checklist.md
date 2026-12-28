# Final Submission Checklist (Project Phase II)

Deadlines: **thesis softcopy + consent form by 31 Dec 2026** (Google Form), **final evaluation 4–5 Jan 2027**
(in person, ECD dept, PPT ≤ 20 slides, 15 min incl. discussion), **graduation 5 Sep 2027**.

Tick each box when done. "You" items must be done by you; "Ma'am" items need Dr. Radke.

## Ready (already in the repo)

- [x] Working app with the three-pane UI and v2 per clause — `venv\Scripts\python app\main.py`
- [x] IEEE paper — `paper/main.pdf`; Springer (LNNS) paper for ICIVC — `paper/main_springer.pdf`
- [x] Final deck, 20 slides with speaker notes — `docs/report/MT24AAI187_Final_Eval.pptx`
- [x] Thesis format template — `docs/report/MT24AAI187_Thesis_Template.docx`
- [x] Thesis figures — `docs/thesis_figures/*.png`
- [x] Study guide (terms, law, metrics, Q&A) — `docs/study_guide.md`

## This week (by 15 Dec)

- [ ] **You + Ma'am:** decide the thesis title (needed for the cover, declaration and consent form)
- [ ] **You:** show Ma'am `paper/main_springer.pdf` and get her OK to submit
- [ ] **You:** submit the Springer PDF to **ICIVC 2027** (https://www.scrs.in/conference/icivc2027): create the
      submission account yourself, add Ma'am as co-author. Keep the submission ID and confirmation email.
- [ ] **You:** email the organisers: "Can an accepted paper be presented online, and is it still included in the
      Springer proceedings?"
- [ ] **You:** ask the library how to get the plagiarism report (Drillbit/Turnitin) and how long it takes
- [ ] **You:** check the programme name and the programme/department codes in the academic rule book
      (cover page and spine)
- [ ] **You:** push the branch to GitHub and merge into `master` (the slide links to the repo)

## Thesis writing (15–26 Dec)

- [ ] **You:** write every chapter yourself in `MT24AAI187_Thesis_Template.docx`
      (Introduction, Literature Review, System Design and Methodology, Data and Evaluation Method,
      Results and Discussion, Conclusion and Future Work). Do not paste text from the paper, README,
      study guide or slides.
- [ ] **You:** insert figures from `docs/thesis_figures/` with captions below (Insert Caption), tables with
      captions above
- [ ] **You:** Abstract (one page), Nomenclature (full forms), List of Publications
      ("submitted to ICIVC 2027, result awaited")
- [ ] **You:** References numbered in order of first citation, cited as [1], [2] …
- [ ] **You:** update the Index and the Lists of Figures/Tables (right-click → Update Field)
- [ ] **Ma'am:** review the draft

## Paperwork (26–30 Dec)

- [ ] **You:** plagiarism report; add it with the Non-Plagiarism Certificate
- [ ] **You:** AI-tool undertaking — declare truthfully that Claude helped with code, the paper draft, the
      slides, the study guide, the thesis template and figures (not the thesis text)
- [ ] **You, Ma'am, HoD:** sign the consent form for digital archiving
- [ ] **You:** submit the thesis softcopy + consent form on the Google Form **by 30 Dec** (deadline 31 Dec)

## Before the final evaluation (1–3 Jan)

- [ ] **You:** print and perfect-bind **3 copies** (you, Ma'am, department): light sky blue cover,
      VNIT building photo on the back, one-sided printing
- [ ] **You:** update slide 18 if the paper status changes; rehearse the talk twice (≈10 min + demo)
- [ ] **You:** test the demo on your laptop with a real PDF contract, not just the sample

## On presentation day

- [ ] Start Ollama and warm the model (keeps it loaded 60 min; a cold first v2 click took ~4 min in testing):
      `curl -s http://localhost:11434/api/generate -d "{\"model\":\"gemma4:e4b\",\"prompt\":\"hi\",\"stream\":false,\"keep_alive\":\"60m\"}"`
- [ ] Start the app 15 min before your slot: `venv\Scripts\python app\main.py`, open http://127.0.0.1:5000,
      upload `demo_contracts\StartupIndia_NDA_Template.pdf` once (loads the models, ~60 s), then
      **Analyse with v2** once on clause 12. Which real contracts to show: `demo_contracts\README.md`
- [ ] Carry the deck on a USB drive and the PDF paper as backup

## Optional, if time allows

- [ ] Blind review of v2 outputs (`evaluation/results/compare/review_blind.csv`, 60 rows; don't open
      `review_key.json` first) — strengthens the thesis and a later camera-ready paper
- [ ] Verify the 50 Label Studio pre-labels (`label_studio/prelabels_50.csv`, mark Y)
