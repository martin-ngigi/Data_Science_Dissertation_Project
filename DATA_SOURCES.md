# Data sources

Every figure in the API and the dashboard is derived from the sources below. The survey comes with the project as
`FinAccess.zip`. The running app never reads it: it reads only the aggregated results and trained models that the
pipeline makes from it (see [How the data is used](#how-the-data-is-used)).

| Source | Publisher | Used for | In this repository |
|---|---|---|---|
| [2024 FinAccess Household Survey](#1-2024-finaccess-household-survey) | Central Bank of Kenya, Kenya National Bureau of Statistics, FSD Kenya | All estimates, models and predictions | Yes: `FinAccess.zip` |
| [Washington Group Short Set on Functioning](#2-washington-group-short-set-on-functioning) | Washington Group on Disability Statistics | Definition of disability and its types | Not needed: the questions are part of the survey |
| [Kenya county boundaries](#3-kenya-county-boundaries) | rKenyaCensus (Shelmith Kariuki), from the 2019 census | County map | Yes: `inclusion/data/kenya_counties.json` |

## 1. 2024 FinAccess Household Survey

The national survey of access to and use of financial services in Kenya. It is managed by the Central Bank of Kenya (CBK)
with the Kenya National Bureau of Statistics (KNBS) and Financial Sector Deepening Trust (FSD) Kenya. Fieldwork took place
in 2024 and the results were published in December 2024.

- **File used:** the anonymised, weighted public dataset in SPSS format (`2024_Finaccess_Publicdata.sav`), stored in
  `FinAccess.zip` at the root of the project. The zip also holds a CSV copy, the questionnaire, the manual and the launch
  documents. CBK also publishes Stata and Excel versions.
- **Original source:** CBK, [Financial inclusion and datasets](https://www.centralbank.go.ke/publications/pub_7251/financial-inclusion-and-datasets/finaccess-2024-anonymized-weighted-dataset-stata/).
  The report, infographics and datasets are also published by KNBS and FSD Kenya.
- **Documentation:** [Main report](https://www.centralbank.go.ke/wp-content/uploads/2024/12/2024-FINACCESS-HOUSEHOLD-SURVEY-MAIN-REPORT.pdf),
  [survey manual](https://www.centralbank.go.ke/wp-content/uploads/2024/12/2024-FinAccess-Household-Survey-Manual.pdf),
  [KNBS report page](https://www.knbs.or.ke/reports/2024-finacess-household-survey-report/).
- **Population analysed:** adults aged 18 and over (`filt == 1`), as in the official headline figures. 44 adults whose
  digital module is entirely blank are left out, which leaves **19,706 adults in 1,849 enumeration areas**, 1,209 of them
  with a disability.
- **Weights:** `indWeight`, the individual weight supplied with the data. Results are shown with the weight capped at its
  95th percentile (trimmed), and the Factors page also offers the full weights and no weights.
- **Terms:** use the data under the publisher's terms of use, and cite the survey in any work that uses it.

### Variables read

`research/prep.py` reads only these columns. GPS centroids are never loaded.

| Purpose | Variables |
|---|---|
| Disability (Washington Group questions) | `A24i` seeing, `A24ii` hearing, `A24iii` walking, `A24iv` remembering or concentrating, `A24v` self-care, `A24vi` communicating |
| Design and weights | `filt` (adult), `indWeight`, `A07` (enumeration area, the cluster), `A08` (rural or urban), `county` |
| Background | `Sex`, `Age`, `A18`, `Education`, `Quintiles` (wealth), `Marital`, `livelihoodcat`, `ID_card`, `T3` (distance to a service point), `S6` (network coverage), `fl_score` (financial literacy), `PWD` |
| Digital inclusion index (0–7) | `mobile_ownership_2`, `S1`, `S2__2` (smartphone), `S3` (internet use), `S7_5` (apps), `S7_1` (online transactions), `S5__4` (online government services) |
| Financial inclusion index (0–6) | `bank_usage2`, `C1_1a`, `C1_1b`, `C1_32` (formal savings), `formal_non_digital_loan_fnl`, `Insurance_including_NHIF_fnl`, `Pension_usage`, `Sacco_usage`, `Microfinance_usage_fnl`, `Savings_formal`, `bank_usage` |
| Digital financial services | `mobile_money_use`, `Digital_credit_usage_fnl`, `Mobile_bank_usage` |
| Financial exclusion | `Overall_Access_fnl` (3 = excluded) |

## 2. Washington Group Short Set on Functioning

Six questions on difficulty with seeing, hearing, walking, remembering or concentrating, self-care and communicating,
developed by the [Washington Group on Disability Statistics](https://www.washingtongroup-disability.com/) for censuses and
surveys. FinAccess 2024 asks them as `A24i` to `A24vi`.

Following the Washington Group's recommended cut-off, a person has a disability if they answer "a lot of difficulty" or
"cannot do at all" to at least one question. Types are grouped as sensory (seeing, hearing), physical (walking, self-care),
cognitive or communication, and multiple (more than one area).

## 3. Kenya county boundaries

The outlines of the 47 counties on the map come from `KenyaCounties.shp` in the R package
[rKenyaCensus](https://github.com/Shelmith-Kariuki/rKenyaCensus), which is built from the 2019 Kenya Population and
Housing Census. `research/county_map.py` simplified them for display, and they are stored in `inclusion/data/kenya_counties.json` under the MIT
licence (`inclusion/data/LICENCE.txt`). County codes follow the KNBS numbering, 1 (Mombasa) to 47 (Nairobi), which is the
same numbering as the survey's `county` variable.

## Derived data in this repository

These files are produced by the pipeline (`python manage.py run_pipeline`) and
hold only aggregates, model scores and trained models:

| Path | Contents | Made by |
|---|---|---|
| `research/results/stats.json` | Weighted shares, odds ratios and mediation results (research questions 1 to 3) | `research/stats.py` |
| `research/results/transfers.json` | Cash-transfer check | `research/transfers.py` |
| `research/results/ml_dig_excl.json`, `ml_fin_excl.json` | Model scores and fairness by group (research questions 4 and 5) | `research/ml.py` |
| `research/results/chart_data.json` | Weighted shares, ranges and breakdowns behind the API | `research/chart_data.py` |
| `research/results/pwd_models.json` | Results of the models for persons with disabilities | `research/pwd_models.py` |
| `research/results/*.png` | Figures for the dissertation | `research/figures.py`, `research/extra_figs.py`, `research/more_figures.py` |
| `artifacts/*.json`, `artifacts/metadata.json` | Trained models and their settings, used by `/api/predict/` | `research/train_models.py` |

## How the data is used

1. `python manage.py extract_data` unpacks `FinAccess.zip` into `data/FinAccess/`, leaving out macOS metadata.
2. `python manage.py run_pipeline` reads `data/FinAccess/2024_Finaccess_Publicdata.sav` (extracting the zip first if
   needed) and writes the derived files listed above.
3. The API and the dashboard read only those derived files. They never open the zip or the survey file.

The extracted files and anything with one row per person (`data/`, `*.sav`, `*.pkl`, `*.npz`) are excluded in
`.gitignore`, so only the zip itself is committed. The dataset remains the publishers' work: use and share it under
CBK's terms of use, and cite it as below.

## How to cite

> Central Bank of Kenya, Kenya National Bureau of Statistics and FSD Kenya (2024). *2024 FinAccess Household Survey*.
> Nairobi: Central Bank of Kenya.

> Washington Group on Disability Statistics. *The Washington Group Short Set on Functioning (WG-SS)*.

> Kariuki, S. (2020). *rKenyaCensus: 2019 Kenya Population and Housing Census data* [R package].
