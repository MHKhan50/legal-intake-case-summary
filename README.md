# Legal Intake Case Summary: Clause Triage

[![CI](https://github.com/MHKhan50/legal-intake-case-summary/actions/workflows/ci.yml/badge.svg)](https://github.com/MHKhan50/legal-intake-case-summary/actions/workflows/ci.yml)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25128654.svg)](https://doi.org/10.5281/zenodo.25128654)

**When a contract arrives for review, which clauses must a lawyer read, and can a cheap ranker find them so the lawyer
reads a fraction of the document without missing them?**

Version `0.1.0` · Python 3.9+ · numpy, scikit-learn · CPU only, about 3 minutes

Contract intake is a triage step: before any summary is written, someone has to find the clauses that change the risk
of the deal (liability caps, non-competes, change of control, termination rights). This project measures how well two
cheap scorers do that on real, lawyer-annotated contracts, and what it costs in reading.

## Data
**CUAD v1** (Hendrycks, Burns, Chen and Ball, 2021, NeurIPS Datasets and Benchmarks; CC BY 4.0): 510 commercial
contracts from SEC filings, with spans annotated by lawyers for 41 categories. The four metadata fields (document name,
parties, agreement date, effective date) are left out, which leaves **37 clause categories**. Split: the official CUAD
test set (102 contracts); the other 408 are for training. The data is downloaded from the authors' GitHub repository
into `data/` and is not committed.

Each contract is split into sentence-like units (28,984 in the test contracts). A unit is labelled with a category if
it overlaps an annotated span.

## Scorers
- **describe** (zero-shot): TF-IDF cosine between each sentence and the category's name plus its official CUAD
  description. No labels used.
- **supervised**: TF-IDF (1-2 word grams) and a logistic regression per category, trained on the 408 train contracts.

## Metrics
- **Presence AUROC:** does the contract contain the clause at all? The contract's score is its highest sentence score.
- **Hit@k:** among contracts that contain the clause, how often an annotated sentence is in the top k.
- **Recall and reading budget:** a reviewer reads the top k sentences for every category. Recall is the share of all
  clauses present that are caught; reading is the share of the contract's sentences that this adds up to.
- Interval: bootstrap over test contracts (paired).

## Results
102 test contracts, 37 categories.

| Scorer | Presence AUROC (macro) | Hit@3 (macro) | k=1: recall / read | k=3: recall / read | k=5: recall / read | k=10: recall / read |
|---|---|---|---|---|---|---|
| describe | 0.811 | 0.390 | 0.176 / 7.4% | 0.407 / 17.2% | 0.509 / 24.3% | 0.639 / 35.6% |
| supervised | 0.927 | 0.855 | 0.777 / 9.0% | 0.903 / 21.1% | 0.937 / 29.9% | 0.961 / 44.8% |

![Scorer comparison](figures/scorers.png)

Supervised minus describe, recall at k = 3: **+0.460 [+0.412, +0.511]**. Per category: `results/summary.md`.

**What the numbers say**
1. **A reviewer can read about a fifth of a contract and catch 90% of the clauses.** With the supervised ranker and
   three sentences per category, 21% of the sentences hold 90.3% of the annotated clauses; five per category reach
   93.7% at 30%.
2. **Describing a clause is not enough.** The zero-shot scorer knows roughly whether a clause is present (AUROC 0.81)
   but rarely points at it: hit@3 is 0.39. Contract wording does not use the words of the category description
   ("Covenant Not To Sue" 0.08, "Volume Restriction" 0.00, "Exclusivity" 0.06).
3. **The remaining misses are the hard clauses, not the rare ones.** Liquidated damages (0.36), warranty duration
   (0.60) and post-termination services (0.69) are missed most, because their wording overlaps ordinary payment and
   term clauses. Common, formulaic clauses (governing law, anti-assignment, renewal term) are at or near 1.00.
4. **Ten percent of clauses still need the whole document.** At k = 3 about one clause in ten is missed, so a ranker can
   order the reading; it cannot replace it. The trade-off is explicit in the table.

**Limits.** One split (the official test set); categories with fewer than 10 test contracts are noisy (Source Code
Escrow has one, Price Restrictions none); sentence splitting is rule-based, so a long clause can span units; scores are
from bag-of-words models, a baseline that a fine-tuned encoder or a local LLM would be compared against.

## Run
```bash
bash scripts/run.sh
```
Outputs: `results/summary.md` and `results/summary.json`.

## Related work
- Hendrycks, Burns, Chen and Ball (2021). CUAD: an expert-annotated NLP dataset for legal contract review. NeurIPS
  Datasets and Benchmarks.
- Chalkidis et al. (2022). LexGLUE: a benchmark dataset for legal language understanding in English. ACL.

## Licence and citation
Code: MIT. See `CITATION.cff`. CUAD keeps its own licence (CC BY 4.0).

## Development

```bash
make install   # dependencies
make test      # unit tests
make lint      # ruff lint and format check
```

Every push runs lint and tests on Python 3.10 and 3.12 (GitHub Actions).

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).
