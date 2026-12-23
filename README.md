# Digital and Financial Inclusion API

Django REST Framework service and research code for the dissertation *Modelling and Analysis of Digital and Financial
Inclusion Among Persons with Disabilities in Kenya Using Machine Learning*.

## Start the API

Python 3.12 or later. On macOS, XGBoost also needs OpenMP (`brew install libomp`).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=1
python manage.py runserver
```

Open http://127.0.0.1:8000/api/docs/ for interactive documentation (it loads its page assets from a CDN).

## Endpoints (all under `/api/`)

| Path | Purpose | Options |
|---|---|---|
| `summary/` | Headline results | |
| `indicators/` | RQ1, indicators by disability status | `group`, `weight` |
| `disability-types/` | RQ1, exclusion by type of disability | `weight` |
| `factors/` | RQ2, odds ratios | `outcome`, `weight` |
| `mediation/` | RQ3 | `weight` |
| `models/`, `importance/` | RQ4, performance and drivers | `outcome` |
| `fairness/` | RQ5, performance by group | `outcome`, `model` |
| `charts/`, `charts/<name>/` | Charts as PNG | |
| `options/` | Accepted values for predictions | |
| `predict/`, `predict/batch/` | POST, risk for one person or up to 100 | |

`weight`: `unweighted`, `trimmed` (default), `full`. `outcome`: `digital` (default), `financial`.
`model`: `logistic_regression`, `random_forest`, `xgboost` (default). `group`: `digital`, `digital_finance`, `financial`, `summary`.

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/predict/ -H "Content-Type: application/json" -d '{
  "functioning": {"seeing": 1, "hearing": 1, "walking": 3, "remembering": 1, "self_care": 1, "communicating": 1},
  "age": 62, "gender": "Female", "education": "Primary", "wealth_quintile": "Q2", "marital_status": "Widowed",
  "livelihood": "Agriculture", "residence": "Rural", "county": 15, "distance_to_service_point": "3-5km",
  "has_id_card": true, "financial_literacy": 1}'
```

## Repeat the analysis

The survey file is not included. Get the 2024 FinAccess public data (`.sav`), then:

```bash
pip install -r requirements-research.txt
python manage.py run_pipeline "/path/to/2024_Finaccess_Publicdata.sav"
```

| Script in `research/` | Step |
|---|---|
| `prep.py` | Cleaning, disability definition, indices |
| `stats.py`, `transfers.py` | RQ1 to RQ3, cash-transfer check |
| `ml.py` | RQ4 and RQ5, one run per outcome |
| `chart_data.py`, `figures.py`, `extra_figs.py`, `more_figures.py` | Charts |
| `train_models.py` | Exports the models to `artifacts/`, only if they reproduce the reported scores |

## Settings (environment variables)

| Name | Meaning |
|---|---|
| `DJANGO_SECRET_KEY` | Required unless `DJANGO_DEBUG=1`. Use a long random value |
| `DJANGO_DEBUG` | `1` for local development only |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names |
| `PREDICT_API_KEY` | If set, predictions need the same value in `X-API-Key` |

Before any public deployment: serve over HTTPS, set `PREDICT_API_KEY`, and use a shared cache (the request limit is
otherwise counted separately in each server process).

## Responsible use

The models describe patterns in a survey. They must not be used to refuse, limit or price a service for any person. The
financial model finds only about one in five financially excluded people with physical disabilities. Requests are not stored.
