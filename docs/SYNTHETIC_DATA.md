# Synthetic Bayesian training data

`backend/data/synthetic_bayesian_training.csv` contains 240 deterministic, generated application-like records. Regenerate it with:

```powershell
Set-Location .\backend
python .\scripts\generate_synthetic_bayesian_data.py
```

The generator uses seed `20261123`. None of the rows represent real applicants, lender records, or observed default outcomes. The target `synthetic_risk_class` is assigned by a fictional teaching rubric: adverse credit history, high EMI burden and negative bank cashflow contribute two points each; reported income below a configured threshold, incomplete/review-pending/rejected mandatory documents, and unaccepted income evidence contribute one point each. A total of three or more points is labelled `high`; all other rows are `lower`.

The application uses a categorical Naive Bayes model with Laplace smoothing (`alpha=1`). Its features are employment type, reported income versus configured policy, mandatory-document state, income-evidence state, EMI-burden band, credit-history category and bank-cashflow category. Missing fields are omitted from the likelihood calculation and returned as missing evidence. The UI displays the posterior, evidence coverage, training case count and per-feature class likelihoods. Every output is marked synthetic and illustrative; it is not a credit score, approval or rejection, and must not replace a human review. Do not use this invented rubric as real lender policy.

## Separate UCI classification experiment

The UCI Credit Approval dataset is a distinct academic benchmark and is not the source for the application's Bayesian probabilities. The official repository describes 690 instances and 15 anonymized input attributes; no business meanings are assigned to A1–A15. The class is recorded separately. Official source and download: [UCI Machine Learning Repository — Credit Approval](https://archive.ics.uci.edu/dataset/27/credit+approval), DOI `10.24432/C5FS30`, CC BY 4.0.

`backend/scripts/run_uci_credit_approval_experiment.py` implements a reproducible categorical Naive Bayes benchmark. It preserves A1–A15 as anonymous tokens, treats `?` as missing, infers numeric-valued columns from training rows and quartile-bins them using training-only cut points, and uses a fixed-seed 80/20 stratified holdout. It reports accuracy, positive-class precision/recall/F1 and a confusion matrix. To run it, download the original `crx.data` file from UCI into `backend/data/crx.data`, then run:

```powershell
Set-Location .\backend
python .\scripts\run_uci_credit_approval_experiment.py --output .\data\uci_credit_approval_metrics.json
```

The UCI data has not yet been downloaded into this workspace, so no UCI metrics are reported. Run the script against the original file before citing results or completing the CA-2 report. The holdout is a small historical benchmark and does not validate current loan policy or real applicants.
