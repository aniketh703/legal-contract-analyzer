# Chapter 2 Literature Review: question sheet and references

**How to use this.** Answer each question yourself in 3–6 sentences, from the paper's abstract and introduction.
Don't use a chatbot for the answers and don't copy sentences from this file or from the abstracts. The
"pointers" are facts to check, not text to paste. Mention this sheet in your AI-use undertaking.

**For every paper, answer the same three things:** What did they do? What did they find? What does it not do
for an Indian contract clause?

Target: 8–10 pages. Names in [brackets] are temporary keys; replace them with [1], [2] … at the end, in the
order they first appear in the whole thesis (Chapter 1 counts too).

---

## 2.1 Contract datasets and clause analysis (about 2 pages)

1. What is CUAD, who labelled it, and which country's contracts does it contain? Why did you still train on it? [cuad]
   - Pointers: 13,000+ annotations, 41 categories; you used 9,447 clauses mapped to 39 of your 47 types.
2. How does LEDGAR differ from CUAD in what it labels? [ledgar]
   - Look for: where the contracts come from, how the labels were obtained, how many labels.
3. ContractNLI does not classify clauses. What question does it ask about a contract, and why does it also return
   evidence spans? [contractnli]
   - Pointers: 607 contracts; each hypothesis is entailed, contradicted or not mentioned.
   - Connect it: your v2 also has to show the text that supports each risk.
4. CLAUDETTE looks for unfair clauses. In which kind of document, and under which legal system? [claudette]
5. Which of your clause types carry over from US data, and which 8 did you have to write yourself? Why?
   - Pointers: Arbitration, Confidentiality, Indemnification, ForceMajeure, GST, StampDuty, SpecificPerformance, DPDP.

## 2.2 Legal language models (about 1.5 pages)

6. In your own words, what are "pre-training" and "fine-tuning" in BERT? [bert]
7. What different ways of adapting BERT to law did LEGAL-BERT compare? [legalbert]
8. CaseHOLD asks when legal pre-training helps. What is their answer? [casehold]
   - Connect it: fine-tuned InLegalBERT beat TF-IDF on accuracy (85.6% vs 82.5%) but lost on macro-F1
     (0.708 vs 0.740). Does that fit their argument? (Save the numbers themselves for Chapter 5.)
9. What was InLegalBERT trained on, and on what kind of tasks was it tested? How is your use different? [inlegalbert]

## 2.3 Legal AI for Indian law (about 1.5 pages) — the most important section for your gap

10. What does ILDC contain and what does it predict? [ildc]
    - Pointers: about 35,000 Supreme Court cases; outcome prediction with explanations.
11. LeSICiN finds relevant statutes for Indian legal text. What is its input, and which law does it cover? [lesicin]
    - Pointers: input = facts of a case; statutes = Indian Penal Code.
12. So how is your task different from LeSICiN's? Give at least two differences.
    - **Careful:** because of LeSICiN you cannot write "nobody links Indian legal text to statutes".
      Your claim is narrower: contract *clauses*, and contract law. Check that Chapter 1.2 says the same.

## 2.4 Information retrieval (about 2 pages)

13. What does TF-IDF reward, and what does BM25 add to it? [tfidf], [bm25]
14. What can dense retrieval match that BM25 cannot? What does FAISS do? [dpr], [faiss]
    - Careful: DPR *trains* its encoders for retrieval. You used pretrained InLegalBERT embeddings with mean pooling.
15. How does Reciprocal Rank Fusion combine two ranked lists, and why does it need no training? [rrf]
    - Describe it in words here; the equation goes in Chapter 3.
16. What is hubness? Explain it with an everyday example. [hubs]
    - Only introduce it. Your S.28 finding belongs in Chapter 5.

## 2.5 RAG, hallucination and citations (about 2 pages)

17. What problem does RAG solve, and what are its two parts? [rag]
18. What is hallucination, and why is it worse in law than in casual use? [hallucination], [legalfictions]
    - Pointers: Dahl et al. report hallucination in at least 58% of answers to verifiable legal questions (US cases).
19. Does adding RAG remove hallucination from commercial legal tools? [halfree]
    - Pointers: the May 2024 arXiv version reports 17–33% for the tools tested; check the figure in the
      published 2025 article before you quote it.
20. How does ALCE judge whether a citation supports a sentence? [alce]
21. How is your approach different: who checks the citation in v2, the model or the code? What can this check
    *not* catch?
    - Pointer: a quote can be genuine and the legal conclusion still wrong.
22. Why run a small model locally instead of a cloud API? Give one advantage and one cost. [gemma], [ollama]

## 2.6 Research gap (about 1 page)

23. Fill in Table 2.1 yourself (Yes / No / Partly). If you can't point to a line in the paper, don't write Yes.

| Work | Indian law? | Clause level? | Finds statute sections? | Checks its citations? | Tested against court-applied sections? |
|---|---|---|---|---|---|
| CUAD | | | | | |
| ContractNLI | | | | | |
| CLAUDETTE | | | | | |
| InLegalBERT | | | | | |
| LeSICiN | | | | | |
| ALCE | | | | | |
| This work | | | | | |

24. From the table, state the gap in two sentences. Start with "Among the works reviewed here, …", not "No one has …".
25. Which chapter of your thesis answers each part of the gap?

---

## Reference list (29 in total; the minimum is 25)

One uniform style (IEEE). List only works you actually cite in the text.

### New: 16 to add

Papers 1–14 were checked on 25 Dec 2026 against Crossref, the ACL Anthology or the JMLR site.

1. **[claudette]** M. Lippi, P. Pałka, G. Contissa, F. Lagioia, H.-W. Micklitz, G. Sartor, and P. Torroni, "CLAUDETTE: An automated detector of potentially unfair clauses in online terms of service," *Artificial Intelligence and Law*, vol. 27, no. 2, pp. 117–139, 2019, doi: 10.1007/s10506-019-09243-2.
2. **[ledgar]** D. Tuggener, P. von Däniken, T. Peetz, and M. Cieliebak, "LEDGAR: A large-scale multi-label corpus for text classification of legal provisions in contracts," in *Proc. 12th Language Resources and Evaluation Conf. (LREC)*, Marseille, France, 2020, pp. 1235–1241. https://aclanthology.org/2020.lrec-1.155/
3. **[contractnli]** Y. Koreeda and C. D. Manning, "ContractNLI: A dataset for document-level natural language inference for contracts," in *Findings of the ACL: EMNLP 2021*, 2021, pp. 1907–1919, doi: 10.18653/v1/2021.findings-emnlp.164.
4. **[casehold]** L. Zheng, N. Guha, B. R. Anderson, P. Henderson, and D. E. Ho, "When does pretraining help? Assessing self-supervised learning for law and the CaseHOLD dataset," in *Proc. 18th Int. Conf. Artificial Intelligence and Law (ICAIL)*, 2021, pp. 159–168, doi: 10.1145/3462757.3466088.
5. **[ildc]** V. Malik, R. Sanjay, S. K. Nigam, K. Ghosh, S. K. Guha, A. Bhattacharya, and A. Modi, "ILDC for CJPE: Indian legal documents corpus for court judgment prediction and explanation," in *Proc. 59th Annu. Meeting ACL and 11th IJCNLP*, 2021, pp. 4046–4062, doi: 10.18653/v1/2021.acl-long.313.
6. **[lesicin]** S. Paul, P. Goyal, and S. Ghosh, "LeSICiN: A heterogeneous graph-based approach for automatic legal statute identification from Indian legal documents," in *Proc. AAAI Conf. Artificial Intelligence*, vol. 36, no. 10, 2022, pp. 11139–11146, doi: 10.1609/aaai.v36i10.21363.
7. **[tfidf]** G. Salton and C. Buckley, "Term-weighting approaches in automatic text retrieval," *Information Processing & Management*, vol. 24, no. 5, pp. 513–523, 1988, doi: 10.1016/0306-4573(88)90021-0.
8. **[dpr]** V. Karpukhin, B. Oğuz, S. Min, P. Lewis, L. Wu, S. Edunov, D. Chen, and W. Yih, "Dense passage retrieval for open-domain question answering," in *Proc. EMNLP*, 2020, pp. 6769–6781, doi: 10.18653/v1/2020.emnlp-main.550.
9. **[hallucination]** Z. Ji *et al.*, "Survey of hallucination in natural language generation," *ACM Computing Surveys*, vol. 55, no. 12, pp. 1–38, 2023, doi: 10.1145/3571730.
10. **[legalfictions]** M. Dahl, V. Magesh, M. Suzgun, and D. E. Ho, "Large legal fictions: Profiling legal hallucinations in large language models," *Journal of Legal Analysis*, vol. 16, no. 1, pp. 64–93, 2024, doi: 10.1093/jla/laae003.
11. **[halfree]** V. Magesh, F. Surani, M. Dahl, M. Suzgun, C. D. Manning, and D. E. Ho, "Hallucination-free? Assessing the reliability of leading AI legal research tools," *Journal of Empirical Legal Studies*, vol. 22, no. 2, pp. 216–242, 2025, doi: 10.1111/jels.12413.
12. **[alce]** T. Gao, H. Yen, J. Yu, and D. Chen, "Enabling large language models to generate text with citations," in *Proc. EMNLP*, 2023, pp. 6465–6488, doi: 10.18653/v1/2023.emnlp-main.398.
13. **[sklearn]** F. Pedregosa *et al.*, "Scikit-learn: Machine learning in Python," *Journal of Machine Learning Research*, vol. 12, pp. 2825–2830, 2011. *(cite in Chapter 3)*
14. **[wilson]** E. B. Wilson, "Probable inference, the law of succession, and statistical inference," *Journal of the American Statistical Association*, vol. 22, no. 158, pp. 209–212, 1927, doi: 10.1080/01621459.1927.10502953. *(cite in Chapter 4, for the 95% intervals)*
15. **[aca1996]** Government of India, *The Arbitration and Conciliation Act, 1996* (Act No. 26 of 1996). *(cite in Chapter 1 or 3)*
16. **[ita2000]** Government of India, *The Information Technology Act, 2000* (Act No. 21 of 2000). *(cite in Chapter 1 or 3)*

### Already in `paper/references.bib`: 13

Only BERT, InLegalBERT and FAISS were re-checked today; the rest are formatted from the .bib file.

17. **[ica]** Government of India, *The Indian Contract Act, 1872* (Act No. 9 of 1872).
18. **[cuad]** D. Hendrycks, C. Burns, A. Chen, and S. Ball, "CUAD: An expert-annotated NLP dataset for legal contract review," in *Proc. NeurIPS Track on Datasets and Benchmarks*, 2021, arXiv:2103.06268.
19. **[bert]** J. Devlin, M.-W. Chang, K. Lee, and K. Toutanova, "BERT: Pre-training of deep bidirectional transformers for language understanding," in *Proc. NAACL-HLT*, 2019, pp. 4171–4186, doi: 10.18653/v1/N19-1423.
20. **[legalbert]** I. Chalkidis, M. Fergadiotis, P. Malakasiotis, N. Aletras, and I. Androutsopoulos, "LEGAL-BERT: The muppets straight out of law school," in *Findings of the ACL: EMNLP 2020*, 2020, pp. 2898–2904.
21. **[inlegalbert]** S. Paul, A. Mandal, P. Goyal, and S. Ghosh, "Pre-trained language models for the legal domain: A case study on Indian law," in *Proc. 19th Int. Conf. Artificial Intelligence and Law (ICAIL)*, 2023, pp. 187–196, doi: 10.1145/3594536.3595165.
22. **[bm25]** S. Robertson and H. Zaragoza, "The probabilistic relevance framework: BM25 and beyond," *Foundations and Trends in Information Retrieval*, vol. 3, no. 4, pp. 333–389, 2009, doi: 10.1561/1500000019.
23. **[faiss]** J. Johnson, M. Douze, and H. Jégou, "Billion-scale similarity search with GPUs," *IEEE Transactions on Big Data*, vol. 7, no. 3, pp. 535–547, **2021**, doi: 10.1109/TBDATA.2019.2921572. *(the .bib says 2019; vol. 7 no. 3 is July 2021)*
24. **[rrf]** G. V. Cormack, C. L. A. Clarke, and S. Büttcher, "Reciprocal rank fusion outperforms Condorcet and individual rank learning methods," in *Proc. 32nd Int. ACM SIGIR Conf.*, 2009, pp. 758–759, doi: 10.1145/1571941.1572114.
25. **[hubs]** M. Radovanović, A. Nanopoulos, and M. Ivanović, "Hubs in space: Popular nearest neighbors in high-dimensional data," *Journal of Machine Learning Research*, vol. 11, pp. 2487–2531, 2010.
26. **[rag]** P. Lewis *et al.*, "Retrieval-augmented generation for knowledge-intensive NLP tasks," in *Advances in Neural Information Processing Systems*, vol. 33, 2020, pp. 9459–9474.
27. **[kanoon]** Indian Kanoon, "Search engine for Indian law." https://indiankanoon.org (accessed Oct. 2026). *(cite in Chapter 4)*
28. **[gemma]** Gemma Team, Google DeepMind, "Gemma 4 open models," model card. https://ai.google.dev/gemma (accessed Nov. 2026).
29. **[ollama]** Ollama, "Ollama: Run large language models locally," version 0.40.16. https://ollama.com
