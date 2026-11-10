# Kanoon gold set: candidates triaged but not yet entered

Rows already in `kanoon_gold.csv`: KAN-001..004 (S.74 x1, S.27 x3). Not yet read to a holding, so
treat each as a lead, not a row. URL pattern: https://indiankanoon.org/doc/<id>/

| Group | Doc id | Case | Lead |
|---|---|---|---|
| S.27 | 85298798 | Garima Goel v Sorting Hat (Kar HC, 2024-06-25) | cl. 11.5 exclusivity during term held valid prima facie (paras 33-35) |
| S.27 | 32488984 | Shri Sai Entertainment v Sukanya Gupta (Delhi Dist, 2025-05-14) | S.34 challenge, restraint beyond tenure |
| S.27 | 97547525 | Navigators Logistics v Kashif Qureshi (Delhi HC DB, 2024-11-20) | cl. 13 post-employment competition bar; single judge held void; read DB outcome |
| S.74 | 59372340 | Simplex Infrastructures v NHAI (Delhi HC, 2025-10-13) | forfeiture of bid security, S.74 |
| S.74 | 39698263 | K.R. Suresh v R. Poornima (SC, 2025-05-02) | advance/earnest money forfeiture in agreement to sell |
| S.73 / liability | 14609833 | L&T v Bangalore Metro (Kar HC, 2025-05-20) | GCC cl. 2.2 / 8.3 bar monetary claims for employer delay; voidness plea rejected (para 51); read final outcome first |
| S.56 / S.73-74 | 135071834 | Asian Hotels (North) v Harman Singh Bawa (Delhi HC, 2026-08-10) | lease cl. 12.2 and 15.2, force majeure |
| S.73 | 168316066, 184804961, 36290025 | Tommorrowland v HDFC; UPSHA v Abhijeet; Accurate Thermal v SKF | unread |
| S.56 | 13425875, 81406922 | Sanjay Relan v Cosmetic Kitchen; Sanjeevani v Spraystream (Delhi Dist, 2024) | unread |

Dead ends (checked, do not use): Navigators Logistics 97547525 (only an Order VII Rule 11 ruling, no S.27 holding); Dhampur Sugar v IOC 55026874 (clause 3 paraphrased, not quoted); Conso Feeds 46140655 (court read the exclusion clause as inapplicable, not tested under S.73).
Also unread: Mehra Jewel v Miniso 136265589 / 70566753 (lease force majeure), Sarawjeet Singh v Asian Hotels 89643153, Vision Earthcare v Emparala 22179766 (S.74), Honey Bee v Ruchi Soya 39927074 (jurisdiction).
Rows now in the CSV: KAN-001..007 (adds S.28 insurance limitation clause, S.56 lease force majeure, S.62/S.11 arbitration clause).
Rows KAN-008 (Sorting Hat, S.27) and KAN-009 (Residency Resorts, SRA S.14/S.41, first out-of-scope row) added later.
More dead ends: Mehra Jewel (cl. 12 only summarised), Sarawjeet Singh 89643153 (S.56 not named for the clause), Vijaya Bank SC 42763766 (bank service-law case), Bakshi Speedways 185850289, ONGC v Afcons 75272622 (cl. 6.3.2 paraphrased), HP v BMD 12482847 (clause valid, appointment was the issue).
Observation: many judgments paraphrase clauses; only about 1 in 4 triaged candidates yields a verbatim, section-applied row.
## After the multi-agent rounds (33 rows, KAN-001..033)
Update: the three leads below were accepted as KAN-034..036 (each row's notes name the rule it bends), so every group now meets its minimum (36 rows).
Previously only S.124-125 indemnity was below minimum (1 row: VPS Healthcare SC 74301703). Closest indemnity leads, each failing one rule:
- 93995502 Supreme Petrochem (Madras HC 2022): court applies S.124/125 but holds the payment clause is not an indemnity at all.
- 188443071 Sovfracht (Bombay HC 2021): rules on indemnity cl. 10, but only the party names S.124/125.
- 121282887 Rajasthan v IL&FS: rules on Art. 12.2 without naming S.124/125.
Twins to avoid: 120530495 (twin of SSIPL 31170754), 77783343 (same as SAIL v Seaspray 92687898).
Agent-rejected leads (paraphrased clause, arbitrator-only finding, counsel-only section): 69789864, 177283947, 36290025, 40857309, 90338172, 156848671, 59372340, 140320726, 173769863, 199041633, 140135085, 115818835, 164538806, 194113105, 97755348, 153014637, 471688, 52274819, 174904953, 65254917, 22387569, 117645480, 104695873, 60010634, 114559643, 97684225, 170150707, 162189575, 160078161, 164941407, 149498448, 59592798, 122588488, 69821193, 70432432, 90526194, 80328596, 17129553, 98863968, 191296068, 35383867, 8779287, 32969415, 85307507, 86861051, 62415180, 42410592.
Dropped at my review: 170998204 (recital, not a clause), 117007427 (only counsel names S.124), 70109272 (NCLAT; not an indemnity clause).

Tooling note: Kanoon returned HTTP 429 after rapid fetching; keep to one request every few seconds.

Avoid: Lily Packers v Vaishnavi Umak / Rahul Sharma (companions of excluded 65505567, likely near-identical clause text).
Still to search: S.124-125 indemnity, S.28 / ARB_S8 / ARB_S11, S.55, S.62, liability caps, and the 6+ other-Act rows (IP assignment, SRA, Stamp Act, Arbitration Act S.34/12(5), consumer, competition, DPDP).
