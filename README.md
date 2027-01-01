# Clause Triage for Contract Intake on CUAD

[![CI](https://github.com/MHKhan50/legal-intake-case-summary/actions/workflows/ci.yml/badge.svg)](https://github.com/MHKhan50/legal-intake-case-summary/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25128654.svg)](https://doi.org/10.5281/zenodo.25128654)

**When a contract arrives for review, which clauses must a lawyer read? Can a cheap ranker find them, so that the
lawyer reads a fraction of the document without missing them? And how many annotated contracts does a team need
before the ranker is worth using?**

Version `0.2.0` · Python 3.10+ · numpy, scipy, scikit-learn, matplotlib · CPU, about 40 minutes for the full run

Contract intake is a triage step. Before any summary is written, someone has to find the clauses that change the risk
of the deal: liability caps, non-competes, change of control, termination rights. This project measures how well
cheap scorers do that on real, lawyer-annotated contracts, and what it costs in reading.

## Dates, money, versions and a register

Rule-based tools that need no model, next to the reading list and the playbook review.

```bash
python -m clausetriage.tools_cli check contract.pdf --old contract_v1.docx --findings findings.json --lang ur
python -m clausetriage.tools_cli register contracts/ --notice-days 90     # register CSV and renewal reminders (.ics)
python -m clausetriage.tools_cli register contracts/ --owners owners.csv   # who looks after each, and the notice date
python -m clausetriage.tools_cli local contract.docx --docx                # UK and Pakistan points, marked Word copy
```

| Part | What it does |
|---|---|
| Input | text, Word or PDF contracts (scanned PDFs through OCR when tesseract is installed) |
| Dates | every date and period with its sentence and its role: start, end, renewal, notice or payment |
| Money | caps, fees, penalties and deposits, with millions and thousands read |
| Versions | sentences added, removed or changed since an earlier version |
| Risk and wording | a score per playbook finding and a total out of 100; wording ideas for a lawyer where a position is missed |
| Register | one row per contract in a folder (parties, governing law, start, end, automatic renewal, largest amount) and calendar reminders early enough to give notice |
| For the client | a short summary in English or Urdu for the lawyer to check before sending |
| Log | a hash-chained record of who checked which contract |

## Easy start (no terminal needed)

1. Download this repository (green **Code** button → **Download ZIP**) and unzip it, or clone it.
2. On a Mac, double-click **`start.command`** (the first time, right-click → Open, because it was downloaded).
   On Windows or Linux, run `python -m clausetriage.ui` after `pip install -e .`.
3. A page opens in your browser. Pick the task, choose your files, press **Run**. The result and every file it
   writes appear on the page, with download links.

The page runs only on your computer and needs the private link printed in the window; nothing is uploaded anywhere.
It is built from the command line, so it always offers exactly what the tool can do.

## Key findings

1. **Reading a fifth of a contract catches 93% of its key clauses.** The best ranker adds the neighbouring sentences to
   each sentence's features. With three sentences per category it catches 92.8% of annotated clauses while the
   lawyer reads 20.1% of the contract. With five per category it catches 95.7% at 28.4%.
2. **Context beats spelling.** Adding the neighbouring sentences gives a significant gain over the plain word model:
   +2.9 points of recall at k = 3 (95% interval +1.2 to +4.7). Adding character n-grams does not give a clear gain
   (+1.0, interval −1.9 to +3.3). CUAD clauses often run across several sentence units, and the context feature sees
   that.
3. **A team needs about 100 annotated contracts.**
   - 25 contracts already give 78.5% recall at k = 3, almost double the zero-shot scorer (40.7%).
   - 100 contracts give 88.4%.
   - Going from 100 to 408 contracts adds only 4.4 more points.
4. **Describing a clause is not enough.** A zero-shot scorer that matches sentences to CUAD's own category
   descriptions knows roughly whether a clause is present (AUROC 0.81) but rarely points at it (hit@3 0.39). Contract
   wording does not use the words of the descriptions.
5. **The remaining misses are the hard clauses, not the rare ones.** Liquidated damages (hit@3 0.64) and warranty
   duration (0.70) are missed most, because their wording overlaps ordinary payment and term clauses. Context helps
   liquidated damages most, raising its hit@3 from 0.36 to 0.64.
6. **Frozen dense encoders do not beat the sparse context scorer.** With the same neighbour feature and the same
   classifier, embeddings from Legal-BERT and BGE-base reach 87.5% and 86.9% recall at k = 3, against 92.8% for the
   TF-IDF context scorer (paired difference −3.7 points, 95% interval −5.4 to −2.2, and −5.6, −8.5 to −3.2). The
   legal-domain model is slightly ahead of the general one. They are close to the sparse models on presence AUROC
   (0.924 and 0.917 against 0.934), so they know a clause is there but point at it less precisely. Fine-tuning the
   encoder, not tried here, is the next step.


## Use it: a reading list for one contract

```bash
python -m clausetriage.review train --out clause-model.joblib     # once: fits on all 510 CUAD contracts
python -m clausetriage.review contract.txt --model clause-model.joblib --out reading-list.md
```

Uses the study's best scorer (finding 1: word TF-IDF plus neighbouring sentences). For each of the 40 CUAD clause
types it marks the top three sentences, with character offsets into the contract, and says what share of the text
it asks the lawyer to read. A type is listed as found only when its best sentence is above the classifier's 50%
point; every other type goes under "Not found by the model: confirm by reading", because the study shows misses
(finding 5) and a triage tool must never assert that a clause is absent. Triage aid only, not legal advice.

Add `--playbook` (or `--playbook examples/playbook.json` with your own positions) to check the found clauses against
the team's positions: governing law, a liability cap, no uncapped liability, non-compete length, renewal notice and
term, termination for convenience, liquidated damages. Each rule comes back as deviation (with the sentence quoted),
ok, present, no value (read the clause) or confirm (the model did not find it). Values are read by rules from the
marked sentences only; a lawyer checks every finding.

Limits: trained on CUAD (US commercial contracts in English); contracts from other jurisdictions or in Urdu need
their own annotated set, about 100 contracts by finding 3.

## Data

**CUAD v1** (Hendrycks, Burns, Chen and Ball, 2021, NeurIPS Datasets and Benchmarks; CC BY 4.0) holds 510 commercial
contracts from SEC filings, with spans annotated by lawyers for 41 categories.
- The four metadata fields (document name, parties, agreement date, effective date) are left out, which leaves
  **37 clause categories**.
- The split is the official CUAD test set (102 contracts); the other 408 are for training.
- The data is downloaded from the authors' GitHub repository into `data/` and is not committed.

Each contract is split into sentence-like units, which gives 28,984 units in the test contracts. A unit is labelled
with a category if it overlaps an annotated span.

## Scorers

| Scorer | What it uses |
|---|---|
| describe | zero-shot: TF-IDF cosine between each sentence and the category name plus its official CUAD description |
| supervised | TF-IDF word 1–2 grams and one logistic regression per category |
| word_char | as supervised, with character 3–5 grams added (spelling variants, defined terms) |
| context | as supervised, plus the mean vector of the sentence before and after (never across contracts) |

All supervised scorers use the same regularisation (C = 4, balanced class weights), fixed before testing.

## Metrics

- **Presence AUROC:** does the contract contain the clause at all? The contract's score is its highest sentence
  score.
- **Hit@k:** among contracts that contain the clause, how often an annotated sentence is in the top k.
- **Recall and reading budget:** a reviewer reads the top k sentences for every category.
  - Recall is the share of all clauses present that are caught.
  - Reading is the share of the contract's sentences that this adds up to.
- **Intervals:** paired bootstrap over test contracts (2,000 resamples).
- **Learning curve:** the context scorer trained on random subsets of 25, 50, 100 and 200 training contracts
  (3 samples each) and on all 408.

## Results

102 test contracts, 37 categories.

| Scorer | Presence AUROC (macro) | Hit@3 (macro) | k=1: recall / read | k=3: recall / read | k=5: recall / read | k=10: recall / read |
|---|---|---|---|---|---|---|
| describe | 0.811 | 0.390 | 0.176 / 7.4% | 0.407 / 17.2% | 0.509 / 24.3% | 0.639 / 35.6% |
| supervised | 0.927 | 0.855 | 0.777 / 9.0% | 0.903 / 21.1% | 0.937 / 29.9% | 0.961 / 44.8% |
| word_char | 0.933 | 0.898 | 0.808 / 9.0% | 0.922 / 21.1% | 0.946 / 29.6% | 0.967 / 44.0% |
| **context** | **0.934** | **0.905** | **0.823 / 8.7%** | **0.928 / 20.1%** | **0.957 / 28.4%** | **0.978 / 42.8%** |
| Legal-BERT, frozen | 0.924 | 0.841 | 0.748 / 8.3% | 0.875 / 18.7% | 0.927 / 26.2% | 0.959 / 39.7% |
| BGE-base, frozen | 0.917 | 0.845 | 0.718 / 8.9% | 0.869 / 20.6% | 0.911 / 29.3% | 0.952 / 43.9% |

The two dense encoders (`nlpaueb/legal-bert-base-uncased` and `BAAI/bge-base-en-v1.5`) were run on a Kaggle T4 GPU
(`notebooks/clausetriage_encoder_gpu.ipynb`, 42 minutes); their embeddings are frozen and only the per-category
logistic regressions are trained. Results: `results/encoder_summary.json`.

![Recall against reading budget](figures/recall_vs_reading.png)

![Dense encoders against the sparse scorers](figures/encoders_vs_sparse.png)

**Paired difference from the supervised scorer, recall at k = 3**

| Scorer | Difference | 95% interval |
|---|---|---|
| describe | −0.460 | −0.511 to −0.412 |
| word_char | +0.010 | −0.019 to +0.033 |
| context | **+0.029** | **+0.012 to +0.047** |

**Paired difference from the context scorer, recall at k = 3**

| Scorer | Difference | 95% interval |
|---|---|---|
| Legal-BERT, frozen | −0.037 | −0.054 to −0.022 |
| BGE-base, frozen | −0.056 | −0.085 to −0.032 |

### How many annotated contracts are needed

| Training contracts | Recall at k = 3 (mean of 3 samples) | Range |
|---|---|---|
| 25 | 0.785 | 0.775 – 0.793 |
| 50 | 0.849 | 0.835 – 0.860 |
| 100 | 0.884 | 0.880 – 0.889 |
| 200 | 0.908 | 0.905 – 0.910 |
| 408 (all) | 0.928 | — |

![Learning curve](figures/learning_curve.png)

### Per category

![Hit@3 per category](figures/per_category.png)

Categories with at least five test contracts are shown. The full table, including the rare categories, is in
`results/summary.md`.

## What this means for a legal team

- **Use the ranker to order the reading, not to replace it.** At k = 3 about one clause in fourteen is still missed,
  mostly in the hard categories above. A reviewer who reads the top 20% first and then skims the rest gets the
  benefit without the risk.
- **Start small.** About 100 annotated contracts get most of the gain, so a firm can build its own ranker from a few
  weeks of normal review work.
- **Do not rely on clause descriptions alone.** Zero-shot matching on descriptions is a poor substitute for even 25
  labelled contracts.

## Limits

- One split (the official test set). Categories with fewer than 10 test contracts are noisy: Source Code Escrow has
  one, Price Restrictions none.
- Sentence splitting is rule-based, so a long clause can span units. The context feature partly makes up for this.
- The dense encoders are used frozen, with mean-pooled embeddings and a linear classifier. Fine-tuned encoders may
  well beat the sparse scorers; this repository does not test that.

## Run

```bash
pip install -e ".[dev]"
pytest -q
clausetriage --data data --out results --figures figures     # full run, about 40 minutes on CPU
clausetriage --curve-sizes 25,100 --curve-seeds 1            # a quicker run
python -m clausetriage.encoder --data data                   # dense encoders (GPU recommended)
```

Outputs:
- `results/summary.json` and `results/summary.md`: all metrics, per category, and the learning curve
- `figures/`: the three figures above

## Project layout

```
src/clausetriage/
  data.py       CUAD download, sentence splitting with offsets, span-to-sentence labels
  models.py     describe, supervised, word_char and context scorers
  evaluate.py   presence AUROC, hit@k, recall at a reading budget, paired bootstrap
  run.py        the `clausetriage` command: scorers, learning curve, tables
  report.py     figures
  encoder.py    dense sentence-encoder scorer for GPU runs
tests/          9 tests: sentence offsets, metrics, context features stay inside each contract, each scorer
```

## Changelog

- **0.2.0:**
  - added the word_char and context scorers, with a significance test against the plain word model
  - added the learning curve
  - added recall-against-reading and per-category figures
  - added the `clausetriage` command and a GPU notebook for dense encoders
  - dense-encoder results (Legal-BERT and BGE-base, frozen) with a paired comparison against the context scorer
  - fits run in parallel across categories
- **0.1.0:** describe and supervised scorers.

## Related work

- Hendrycks, D., Burns, C., Chen, A. and Ball, S. (2021). CUAD: an expert-annotated NLP dataset for legal contract
  review. NeurIPS Datasets and Benchmarks.
- Chalkidis, I. et al. (2022). LexGLUE: a benchmark dataset for legal language understanding in English. ACL.

## Licence and citation

Code: MIT. See `CITATION.cff`. CUAD keeps its own licence (CC BY 4.0).

## Development

```bash
make install   # dependencies
make test      # unit tests
make lint      # ruff lint and format check
```

Every push runs lint and tests on GitHub Actions.

## UK and Pakistan points, and a marked Word copy

`tools_cli local` finds the points a UK or Pakistani lawyer usually checks, quotes each sentence, and says what to
check:
- **UK:** the UK GDPR processing terms, sub-processors, breach notice, international transfers, the liability cap
  and what it is measured against, termination notice, and the courts or arbitration seat.
- **Pakistan:** the Contract Act 1872, liquidated damages under Section 74 (reasonable compensation only), the
  Arbitration Act 1940, the courts named, and stamp duty.

With `--docx` it also writes a Word copy with each point highlighted and a comment saying what to check; the
original file is not changed. A point the rules do not find is never reported as absent.

`register --owners owners.csv` adds who looks after each contract and the last day to give notice, sorted soonest
first. See `examples/services_agreement_uk_pk.txt`.


## Use it as an MCP server

MCP (Model Context Protocol) is the open standard agents and AI apps use to find and call each other's tools.
`clausetriage-mcp` (or `python -m clausetriage.mcp_server`) starts clausetriage as an MCP server over stdio, with no extra packages:
its commands become tools that MUAVİN, other agents, or any MCP client can call. Commands that serve, send, publish
or delete are not offered, so a person still takes those steps. A client configuration looks like:

```json
{"mcpServers": {"clausetriage": {"command": "clausetriage-mcp"}}}
```

## Authors

**Muzammal Hussain**

Software engineer, data scientist and AI researcher based in Glasgow, United Kingdom (ORCID: [0009-0001-2570-5686](https://orcid.org/0009-0001-2570-5686)).

## Reading profiles: tender bids and Masmatix client contracts

`clausetriage-tools local contract.pdf --profile tender` reads a tender's contract terms as a bidder would:
liquidated damages, unlimited or high liability, bonds, payment days, termination for convenience, TUPE, insurance
levels and key personnel. KÂTİP runs this during `analyse --contract-terms`.

`--profile masmatix` reads a client's contract as a software supplier: IP (keep background IP, assign only after
payment), milestones, acceptance, warranty, liability cap, indemnities, change requests, data protection,
non-solicitation and source code. Every point lists what to check; a point not found is never asserted absent.
Try `examples/tender_terms.txt` and `examples/client_contract_masmatix.txt` (both fictional).
