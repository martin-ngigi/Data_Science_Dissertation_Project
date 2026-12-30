# Digital and Financial Inclusion: API and dashboard

Django REST Framework service and research code for the dissertation *Modelling and Analysis of Digital and Financial
Inclusion Among Persons with Disabilities in Kenya Using Machine Learning*.

## Start the website and API

Needs Python 3.12 or later. Check with `python3 --version` first: the Python that comes with macOS is 3.9, and with it
the install below stops with `No matching distribution found for django`. Install a newer one from
[python.org](https://www.python.org/downloads/) or with `brew install python`.

Clone the Repo (ONE TIME COMMAND):
```bash
git clone https://github.com/martin-ngigi/Data_Science_Dissertation_Project.git
cd Data_Science_Dissertation_Project
```
Run the project
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export DJANGO_DEBUG=1
python manage.py runserver
```

On Windows, activate with `.venv\Scripts\activate` and set the variable with `set DJANGO_DEBUG=1` (Command Prompt) or
`$env:DJANGO_DEBUG = "1"` (PowerShell). If XGBoost reports that `libomp` is missing on macOS, run `brew install libomp`.

Open http://127.0.0.1:8000/ for the dashboard and http://127.0.0.1:8000/api/docs/ for interactive API documentation
(the documentation page loads its assets from a CDN; the dashboard loads nothing from other sites).

Every new terminal needs `source .venv/bin/activate` and `export DJANGO_DEBUG=1` again before any `python manage.py`
command. Without the variable, commands stop with `Set DJANGO_SECRET_KEY, or DJANGO_DEBUG=1 for local development`.

### One-time setup: extract the survey data

Run this once after cloning, in a terminal prepared as above. It unpacks `FinAccess.zip` into `data/`, which git
ignores. It is needed only to repeat the analysis; the website and API run without it.

```bash
python manage.py extract_data
```

## Dashboard

| Page | Shows | API endpoints used |
|---|---|---|
| Overview `/` | Headline figures with trends by age, pie charts, map of Kenya with county profiles, main findings and further charts | `summary`, `composition`, `county-measures`, `map`, `prevalence`, `disability-types`, `breakdown`, `indicators`, `distribution`, `index-link`, `counties`, `factors`, `fairness` |
| Inclusion `/inclusion/` | Level of inclusion (pies and rings), use of services, table shaded by type of disability, exclusion by background, spread of scores, all 47 counties | `composition`, `indicators`, `services-by-type`, `breakdown`, `distribution`, `counties` |
| Factors `/factors/` | Odds ratios, education of each group, parts of the gap, link between digital and financial inclusion, cash transfers | `factors`, `composition`, `decomposition`, `index-link`, `mediation`, `cash-transfers` |
| Models `/models/` | Performance, models for persons with disabilities (training approaches, joint model, five groups), people found and false alarms by group, slider to try other cut-offs, a fairer cut-off by type of disability, drivers | `models`, `disability-models`, `service-groups`, `fairness`, `thresholds`, `mitigation`, `importance` |
| Estimate `/estimate/` | Risk of each kind of exclusion, the four profiles, main influences and similar people for a set of answers | `options`, `predict` |
| Actions `/actions/` | Six recommendations, each with its figure, who could act and a link to the evidence | `indicators`, `disability-types`, `importance`, `cash-transfers`, `fairness`, `summary` |
| Model card `/model-card/` | What the models are for, what they must not be used for, results by type of disability, data and limits | `model-card` |

### Screenshots

**Overview:** the headline figures, with pie charts and people figures below.

![Overview page: 61.5% of persons with disabilities are digitally excluded, 13.4% are financially excluded, and 5.1% of adults have a disability](docs/screenshots/overview.png)

**Map of Kenya:** on the Overview page, shaded by county for all adults.

![Map of Kenya on the Overview page, with the counties shaded](docs/screenshots/county-map.png)

| Inclusion | Factors |
|---|---|
| ![Inclusion page: pie charts of the level of digital inclusion with and without disabilities](docs/screenshots/inclusion.png) | ![Factors page: the odds ratio falls from 2.99 to 1.28 as controls are added](docs/screenshots/factors.png) |

| Models | Estimate |
|---|---|
| ![Models page: 82% of digitally excluded people are found and 69% of flags are correct](docs/screenshots/models.png) | ![Estimate page: the form filled in with an example, and the estimated risks](docs/screenshots/estimate.png) |

| Actions | Model card |
|---|---|
| ![Actions page: recommendations, each with its figure and who could act](docs/screenshots/actions.png) | ![Model card page: what the models are for, what they must not be used for, and how well they work](docs/screenshots/model-card.png) |

| Dark appearance | Kiswahili (draft) |
|---|---|
| ![Overview page in dark appearance](docs/screenshots/overview-dark.png) | ![Overview page in Kiswahili](docs/screenshots/overview-kiswahili.png) |

**On a phone:** the sidebar becomes a tab bar.

<img src="docs/screenshots/overview-phone.png" alt="Overview page on a phone, with a tab bar at the bottom" width="280">

### How it is built

The pages are Django templates in `dashboard/templates/`; `dashboard/static/dashboard/dashboard.js` fetches the results from the
API and `charts.js` draws the charts and `motion.js` moves them, so there is no build step and no JavaScript package to install. The design follows
Apple's Human Interface Guidelines: system font, sidebar that becomes a tab bar on phones, light and dark appearance, large touch
targets, and support for reduced motion, reduced transparency and increased contrast. The Light and Dark switch in the header starts from
the device setting and remembers the reader's choice in the browser. Each chart type fits its data: pies, rings and people figures for parts of a whole, small area curves beside headline figures,
lines for ordered groups such as age, columns and bars for comparing amounts, ranked lists, a map and a scatter plot for counties, a shaded
table for many values at once, a waterfall for parts of a total and a segmented scale for one estimate. Every chart can be read with the arrow keys or as a table, and
most can be saved as data (CSV) or as an image (PNG). “Show data” lists the percentages with the number of people interviewed behind each one.
The search field in the top bar (⌘K or Ctrl K) finds pages, charts, services and counties. Its list is built from the pages, and nothing typed is sent to the server.

The header also has an **Easy read** switch (larger text, short sentences and a Listen button on each card that has a short explanation) and a **Kiswahili** version of
the Overview, Inclusion and Actions pages. The Kiswahili is a draft in `dashboard/static/dashboard/sw.js` and should be checked by a fluent speaker.
The Listen button uses the voices of the reader's own device, so it appears in Kiswahili only if the device has a Kiswahili voice.

The county outlines come from the R package rKenyaCensus (MIT licence, see `inclusion/data/LICENCE.txt`) and were simplified with
`research/county_map.py`. The map shows all adults, because too few persons with disabilities were interviewed in each county.

## Endpoints (all under `/api/`)

| Path | Purpose | Options |
|---|---|---|
| `summary/` | Headline results | |
| `indicators/` | RQ1, indicators by disability status | `group`, `weight` |
| `disability-types/` | RQ1, exclusion by type of disability | `weight` |
| `breakdown/` | RQ2, exclusion by background | `outcome`, `by` |
| `counties/` | RQ2, exclusion by county, all adults | `outcome` |
| `county-measures/`, `map/` | RQ2, seven measures by county, and county outlines | |
| `distribution/` | RQ1, share of people at each score | `outcome` |
| `composition/` | RQ1, parts of a whole for pie charts: types, overlap of exclusion, levels, access, education | |
| `prevalence/` | RQ1, disability by age | |
| `services-by-type/` | RQ1, use of services by type of disability | |
| `cash-transfers/` | RQ2, transfers and bank use | `weight` |
| `factors/` | RQ2, odds ratios | `outcome`, `weight` |
| `mediation/` | RQ3 | `weight` |
| `index-link/` | RQ3, financial index at each digital score | |
| `models/`, `importance/` | RQ4, performance and drivers | `outcome` |
| `disability-models/` | RQ4, training approaches and the joint model, tested on persons with disabilities | `outcome` |
| `service-groups/` | RQ4, five groups of persons with disabilities by services used | |
| `fairness/` | RQ5, performance by group | `outcome`, `model` |
| `mitigation/`, `thresholds/` | RQ5, three ways to set the cut-off, and results at every cut-off | `outcome` |
| `decomposition/` | RQ2, what the gap in exclusion is made of | `outcome`, `weight` |
| `model-card/` | Purpose, limits and results of the models | |
| `charts/`, `charts/<name>/` | Charts as PNG | |
| `options/` | Accepted values for predictions | |
| `predict/`, `predict/batch/` | POST, risks, profile, influences and similar people for one person or up to 100 | |

`weight`: `unweighted`, `trimmed` (default), `full`. `outcome`: `digital` (default), `financial`.
`model`: `logistic_regression`, `random_forest`, `xgboost` (default). `by`: `age` (default), `education`, `wealth`. `group`: `digital`, `digital_finance`, `financial`, `summary`.

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/predict/ -H "Content-Type: application/json" -d '{
  "functioning": {"seeing": 1, "hearing": 1, "walking": 3, "remembering": 1, "self_care": 1, "communicating": 1},
  "age": 62, "gender": "Female", "education": "Primary", "wealth_quintile": "Q2", "marital_status": "Widowed",
  "livelihood": "Agriculture", "residence": "Rural", "county": 15, "distance_to_service_point": "3-5km",
  "has_id_card": true, "financial_literacy": 1}'
```

## Repeat the analysis

The 2024 FinAccess public data comes with the project as `FinAccess.zip` (80 MB). It holds the survey file
`2024_Finaccess_Publicdata.sav`, a CSV copy, the questionnaire, the manual and the launch documents.
[DATA_SOURCES.md](DATA_SOURCES.md) lists every data source, its terms and the variables used.

If you have not yet done the [one-time setup](#one-time-setup-extract-the-survey-data), `python manage.py extract_data`
unpacks the zip. It leaves out the macOS metadata in the zip and writes `data/FinAccess/2024_Finaccess_Publicdata.sav`. Without Python,
`unzip FinAccess.zip "FinAccess/*" -x "*.DS_Store" -d data` does the same on macOS and Linux.

Then repeat the analysis. This refreshes `research/results/` and `artifacts/`:

```bash
pip install -r requirements-research.txt
python manage.py run_pipeline
```

`run_pipeline` extracts the zip itself if `data/` is empty. To use a survey file stored elsewhere, give its path:
`python manage.py run_pipeline "/path/to/2024_Finaccess_Publicdata.sav"`.

| Script in `research/` | Step |
|---|---|
| `prep.py` | Cleaning, disability definition, indices |
| `stats.py`, `transfers.py` | RQ1 to RQ3, cash-transfer check |
| `ml.py` | RQ4 and RQ5, one run per outcome |
| `pwd_models.py` | Models for persons with disabilities: training approaches, joint model, latent class analysis |
| `chart_data.py`, `figures.py`, `extra_figs.py`, `more_figures.py` | Charts |
| `train_models.py` | Exports the models to `artifacts/`, only if they reproduce the reported scores |
| `extensions.py` | Cut-offs by type of disability, decomposition of the gap, Holm correction and E-values |
| `dashboard_figs.py`, `extension_figs.py`, `diagrams.py` | Further charts and the black-and-white diagrams of the dissertation |

## Settings (environment variables)

| Name | Meaning |
|---|---|
| `DJANGO_SECRET_KEY` | Required unless `DJANGO_DEBUG=1`. Use a long random value |
| `DJANGO_DEBUG` | `1` for local development only |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated host names |
| `PREDICT_API_KEY` | If set, predictions need the same value in `X-API-Key`. The Estimate page then asks for it |

To run it as a public site (Linux or macOS), on a host that provides HTTPS:

```bash
pip install -r requirements-server.txt
export DJANGO_SECRET_KEY="a long random value" DJANGO_ALLOWED_HOSTS="your.domain" PREDICT_API_KEY="another long random value"
python manage.py collectstatic --noinput
gunicorn config.wsgi --bind 0.0.0.0:8000 --workers 1 --threads 4
```

With `DJANGO_DEBUG` unset the site serves the collected files through WhiteNoise. One worker keeps the request limit exact, because it is
counted separately in each server process; use a shared cache before adding workers.

## Tests

```bash
python manage.py test
```

The accessibility test checks every page against the automatic rules for WCAG 2.2 A and AA with axe-core, in light, dark, easy read, Kiswahili, phone and 400%
zoom views, and follows the Tab key through each page. Start the server first, then:

```bash
pip install -r accessibility/requirements.txt
playwright install chromium
python accessibility/check.py
```

Automatic rules find only some problems. The site has not yet been tested with screen reader users. GitHub runs both kinds of test on every push (`.github/workflows/tests.yml`).

## Responsible use

The models describe patterns in a survey. They must not be used to refuse, limit or price a service for any person. The
financial model finds only about one in five financially excluded people with physical disabilities. Requests are not stored.
