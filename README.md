# ChurnLens | Telecom churn analytics

**Python · Jupyter · Logistic regression · Interactive offline dashboard**

[Notebook](ChurnLens.ipynb) · [Dashboard](demo/index.html) · [Run guide](RUN_GUIDE.md) · [Methodology](#method)

**295 of 495 departures had no recorded complaint in months 1–9.** ChurnLens uses a Python notebook, a logistic regression model and an offline dashboard to show how review capacity changes which departures a retention team can identify.

This is a CSE322 Big Data Analytics course project at Alamein International University. The assessed deliverable is the notebook [`ChurnLens.ipynb`](ChurnLens.ipynb). The README, dashboard and CI workflow are portfolio additions built from the same outputs.

![ChurnLens dashboard overview](docs/screenshots/overview-desktop.png)

## Quick start

Download [demo/index.html](demo/index.html) and open the saved file in a browser. It runs offline without installation.

1. In **Silent churn**, switch between share of departures and risk within a group.
2. Press **Ctrl+K** or **Cmd+K** and choose **Compare scenarios**. Set 10% and 20% to inspect the additional reviews.
3. In **Model performance**, select false negatives to see the complaint breakdown among missed departures.

To reopen a comparison offline, choose **Copy link** and append the selected fragment to the address of another local dashboard copy. The fragment carries the scenario settings without your local file path.

[Read the report](reports/ChurnLens_Report_public.pdf) · [Download the slides](reports/ChurnLens_Presentation_public.pptx) · [Run the notebook](RUN_GUIDE.md)

## The business problem

A team that uses complaint records to prioritize outreach faces a trade-off. A complaint flags a high-risk group, yet most departures come from a much larger group with no recorded complaint in months 1–9. How many month 12 departures could the team identify within a fixed review budget?

## Key findings

All numbers come from [`outputs/results.json`](outputs/results.json), which the notebook writes on every run.

1. **Most churners had no recorded complaint.** 295 of the 495 churners (59.6%) had no recorded complaint in months 1–9. The risk difference is substantial. 83.0% of complainers churned, against 10.1% of non-complainers.
2. **Silent churn concentrates in low call activity.** Among customers without a complaint, the two lowest call bands (0 calls and 1–20 calls) hold 19.2% of these customers but 60.7% of their churners. Their churn rates are 47.1% and 27.1%.
3. **Accuracy is misleading on its own.** On 629 held-out customers the model is 90.5% accurate, while always predicting "stays" would already score 84.4%. At the default 0.50 threshold it finds 44 of the 98 test churners (recall 44.9%) with precision 88.0%.
4. **As a ranking, the model is useful.** Reviewing the top 10% of scores (63 customers) finds 50 churners, 5.09 times the 9.8 a random list would be expected to find. Nine of them had no recorded complaint. With an equal budget of 49 reviews, a complaints-only list finds 41 churners and the model's top 49 finds 43. Expanding the ranked list from 10% to 20% adds 63 reviews and identifies 21 more churners, all with no recorded complaint.

These are retrospective results on one held-out split of a public dataset. They are not a forecast of retention or savings.

## Dashboard

The offline HTML contains eight views. Start with the full cohort, then switch to the held-out group to evaluate review decisions.

| View | Analyst question |
|---|---|
| Overview | What share of departures falls outside the complaint queue? |
| Customer analytics | How do rates, group sizes and Wilson intervals vary by tariff, tenure and complaint status? |
| Silent churn | How does the share of departures differ from the rate within each group? Which call bands stand out? |
| Segment explorer | Which tariff and tenure combinations have too little evidence for a reliable comparison? |
| Model performance | Which cases does the fixed threshold miss? What do the coefficients mean? |
| Review simulator | At 5%, 10% or 20% capacity, how many departures does the ranking identify compared with random selection? |
| Compare scenarios | What does a larger list add, and how much precision does it cost? |
| Methodology | How were the source, repeated profiles and excluded features handled? |

The page embeds an explicit allowlist of aggregates from `results.json`. It contains no customer records and no individual prediction scores. [`tools/build_demo.py`](tools/build_demo.py) builds it from `demo/src/` and refuses to write it if any group, confusion-matrix or split total, any 95% interval, or any capacity calculation is inconsistent.

| | |
|---|---|
| ![Churn patterns](docs/screenshots/churn-analytics.png) | ![Silent churn](docs/screenshots/silent-churn.png) |
| ![Model performance](docs/screenshots/model-performance.png) | ![Capacity simulator](docs/screenshots/retention-simulator.png) |
| ![Light theme](docs/screenshots/theme-light.png) | ![Dark theme](docs/screenshots/theme-dark.png) |
| ![Tariff by tenure](docs/screenshots/segment-explorer.png) | ![Review trade-offs](docs/screenshots/compare.png) |
| ![Methodology](docs/screenshots/method.png) | <img src="docs/screenshots/mobile-compare.png" alt="Mobile comparison" width="200"> |

<img src="docs/screenshots/mobile-segments.png" alt="Segment explorer on a narrow screen" width="260">

<img src="docs/screenshots/mobile.png" alt="Dashboard on a phone-sized screen" width="260">

The screenshots are unedited renders of `demo/index.html`, captured with [`tools/capture_screenshots.mjs`](tools/capture_screenshots.mjs).

## Workflow

```mermaid
flowchart LR
    A["Raw CSV<br/>(unchanged)"] --> B["SHA-256 and<br/>schema check"]
    B --> C["Audit and<br/>row-wise cleaning"]
    C --> D["EDA with 95%<br/>Wilson intervals"]
    C --> E["Group-aware split<br/>(repeated profiles kept together)"]
    E --> F["Pipeline: scaling + one-hot<br/>+ Logistic Regression"]
    F --> G["Held-out evaluation<br/>and capacity simulation"]
    D --> H["outputs/results.json"]
    G --> H
    H --> I["Report and slides"]
    H --> J["Offline dashboard"]
    H --> K["Tests and CI checks"]
```

## Method

- **Data.** 3,150 customer records with 13 predictors and a binary churn label. The file has no missing values. It has 300 exact repeated rows, which are kept and flagged rather than deleted. A sensitivity check with one copy per repeated row gives the same picture (57.4% of churners had no recorded complaint).
- **Exploration.** Churn rates by group with 95% Wilson score intervals and group sizes. Groups with fewer than 30 customers are flagged as too uncertain to compare.
- **Features.** Six usage and account measures, the complaint flag, tariff plan and charge level. Status, Customer Value and Age or Age Group are excluded, with the reasons stated in the notebook.
- **Split.** `StratifiedGroupKFold` (5 folds, seed 42, first fold) keeps identical customer profiles on one side of the split: 2,521 training rows and 629 test rows, with no profile in both.
- **Model.** One scikit-learn `LogisticRegression` inside a `Pipeline` with a `ColumnTransformer`, so scaling and encoding are fitted on training rows only.
- **Evaluation.** Accuracy against the majority baseline, precision, recall, F1 and average precision with Wilson intervals where they apply, the confusion matrix split by complaint status, and precision and recall at fixed review capacities.

## Project structure

```text
ChurnLens.ipynb            assessed notebook (runs top to bottom)
data/raw/                  original UCI CSV, never modified
data/SOURCE.md             citation, licence and checksum
outputs/results.json       every reported number, written by the notebook
outputs/figures/           report figures
reports/                   public report (PDF) and presentation (PPTX)
demo/index.html            offline dashboard (generated)
demo/src/                  dashboard template, styles and script
docs/screenshots/          README screenshots
tools/                     integrity check, notebook runner, builders, result comparison
tests/                     pytest suite
.github/workflows/ci.yml   continuous integration
```

## Reproduce the analysis

Requirements: Python 3.14 (tested with 3.14.7 on Windows 11, CPU only). [`RUN_GUIDE.md`](RUN_GUIDE.md) has the full guide and troubleshooting.

Windows (PowerShell):

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python tools/check_source.py
python tools/run_notebook.py
```

macOS or Linux:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python tools/check_source.py
python tools/run_notebook.py
```

After running the notebook, install the development requirements below and rebuild the dashboard before testing.

## Tests and continuous integration

```bash
python -m pip install -r requirements-dev.txt
python tools/build_demo.py
python tools/build_demo.py --check
python -m ruff check .
python -m pytest -q
```

For browser regressions, use Node.js 22 or later with Chrome or Edge installed. Set `CHROME_PATH` if the executable is outside the standard locations. Run from the project root.

```bash
node --check demo/src/app.js
node tools/test_dashboard.mjs
```

The browser test opens the generated file in an isolated profile and exercises navigation, controls, exports and layout. To refresh the gallery, run `node tools/capture_screenshots.mjs` and inspect the saved PNGs.

The Python suite recomputes the cleaning counts, split, metrics and capacity figures independently from the raw CSV, checks that no training row leaks into the test set, verifies that the dashboard payload equals the results and contains no row-level data, and runs the notebook twice in fresh folders to confirm the results are byte-identical. The reproducibility test takes a few minutes.

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs the same checks on Ubuntu with Python 3.14: dataset integrity, lint, dashboard build check, the test suite, a full notebook execution, a comparison of the new results with the committed ones (counts exact, rates within 2e-6), and a final checksum of the raw data. A separate Ubuntu job runs the browser tests against the generated HTML in the repository. Remote execution remains unverified.

## Data source and licence

Iranian Churn [Dataset]. (2020). UCI Machine Learning Repository. [https://doi.org/10.24432/C5JW3Z](https://doi.org/10.24432/C5JW3Z). Licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The CSV in `data/raw/` is the unmodified file from the UCI archive; see [`data/SOURCE.md`](data/SOURCE.md).

No licence has been chosen for the project code yet. The authors will add one before inviting reuse.

## Limitations

- One public dataset from a single operator, observed once. The results describe association in this data, not cause.
- The test set has only 98 churners, so intervals are wide: recall runs from 35.4% to 54.8%.
- The capacity simulation is retrospective. It shows who would have been on a list, not whether contact would have kept them.
- Only three capacities were computed. The dashboard does not interpolate between them.
- 108 test rows share a score with another row. No tie crosses a capacity cut-off, so the reported counts do not depend on tie order.

## Future work

- Validate the ranking in a randomized pilot with a contact group and a holdout group before any operational use.
- Repeat the evaluation across all five folds to show how much the metrics vary between splits.
- Add probability calibration checks before using scores as probabilities rather than as a ranking.
