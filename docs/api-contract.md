# Group 23 API and Data Contract (v0.1 draft)

Shared by all five modules. Change it only by agreement; every module builds against it.

Stack: Vue 3 front end, FastAPI back end, MySQL database, JWT authentication.
All endpoints are under `/api`, send and return JSON (except login and file upload), and need a `Bearer` token unless marked public.

## 1. Definitions (the two prediction targets)

| Term | Definition |
|---|---|
| `delay_days` | `actual_end - planned_end` in days. Negative means early. |
| `delayed` | `delay_days > 0` |
| `cost_overrun_pct` | `(actual_cost - budget) / budget` |
| `overrun` | `cost_overrun_pct > 0.05` (more than 5% over budget) |

Both are known only for completed projects, so they are the training labels. They are never model features.

**Risk bands** (from a model's probability score, 0 to 1). Starting values; Jewel and Esther may tune them after evaluation, but must agree the final cut-offs with Queen:

| Band | Score |
|---|---|
| Low | below 0.33 |
| Medium | 0.33 to below 0.66 |
| High | 0.66 and above |

## 2. Data dictionary: `projects`

| Field | Type | Required | Rule | Role |
|---|---|---|---|---|
| id | integer | auto | primary key | identifier |
| name | text, up to 255 | yes | not empty | identifier |
| sector | text | yes | one of: road, school, water, health, energy, bridge | feature |
| region | text, up to 100 | yes | not empty | feature |
| budget | decimal | yes | 0 or more | feature |
| planned_start | date (YYYY-MM-DD) | yes | | feature |
| planned_end | date | yes | not before planned_start | feature |
| change_orders | integer | no (default 0) | 0 or more | feature |
| funding_delay_days | integer | no (default 0) | 0 or more | feature |
| status | text | no (default planned) | planned, active, completed, cancelled | filter |
| actual_end | date | no | not before planned_start | outcome (leaks the label) |
| actual_cost | decimal | no | 0 or more | outcome (leaks the label) |

A project is a duplicate if name, region and planned_start all match an existing one.

**Leakage rule:** `actual_end`, `actual_cost` and anything derived from them must not be used as model features. Features must be known at prediction time.

Other tables: `users` (email, password hash, role), `contracts` (project, contractor, value, signed date), `milestones` (project, name, planned date, actual date), `predictions` (see section 4).

## 3. Endpoints

| Method and path | Who | Owner | Purpose |
|---|---|---|---|
| POST `/auth/register` | public | Isaiah | Create an account (always role `analyst`) |
| POST `/auth/login` | public | Isaiah | Form fields `username` (email) and `password`; returns `access_token`, `role` |
| GET `/auth/me` | any | Isaiah | Current user |
| GET `/auth/users` | admin | Isaiah | List users (id, email, role) |
| PUT `/auth/users/{id}/role?role=` | admin | Isaiah | Promote or demote a user. The last admin cannot be demoted (409) |
| GET `/projects` | any | Isaiah | List. Query: `q`, `sector`, `region`, `status`, `sort`, `desc`, `page`, `page_size` (max 200). Returns `items`, `total`, `page`, `page_size` |
| GET `/projects/{id}` | any | Isaiah | One project, plus `delay_days`, `delayed`, `cost_overrun_pct`, `overrun` |
| POST, PUT, DELETE `/projects` | admin | Isaiah | Create, update, delete |
| POST `/import/projects` | admin | Isaiah | Upload CSV or Excel; returns a row-by-row rejection report and quality percentages |
| GET `/summary/kpis` | any | Ethel | Totals and counts for dashboard cards |
| GET `/summary/kpis` | any | Ethel | Totals, status counts, delay and overrun counts and rates, averages |
| GET `/summary/by-sector` | any | Ethel | Per-sector project count, budget, delay and overrun rates |
| GET `/summary/by-region` | any | Ethel | Same per region, ranked by delay rate (worst first) |
| GET `/summary/trends` | any | Ethel | Same per planned-start year, oldest first |
| GET `/summary/at-risk` | any | Ethel | Unfinished projects with the highest latest prediction. Query: `kind` (delay or cost), `limit` |

All `/summary` endpoints except `at-risk` accept optional `sector`, `region` and `status` filters (`at-risk` takes `sector` and `region`). Delay and overrun rates count completed projects only, and are `null` when there are none.
| GET `/reports/summary.xlsx` | any | Ethel | Excel workbook: KPIs, by sector, by region, trends, and every project. Accepts `sector`, `region`, `status` |
| GET `/reports/summary.pdf` | any | Ethel | PDF of the key figures and the three breakdown tables. Same filters |
| GET `/predictions/{kind}/{project_id}` | any | Jewel, Esther | Latest prediction; `kind` is `delay` or `cost` |
| POST `/predictions` | admin | Jewel, Esther | Publish a prediction (used by batch scoring) |
| POST `/scenarios/cost` | any | Esther | What-if: send `project_id` plus any of `sector, region, budget, planned_start, planned_end, change_orders, funding_delay_days`; returns `score`, `band`, `expected_overrun_pct`, `expected_cost`, `reasons`, `model_version` (first version, Esther to confirm) |

Errors use standard status codes: 401 not logged in, 403 wrong role, 404 not found, 409 duplicate, 422 invalid input. The body is `{"detail": "message"}`.

## 4. Prediction object

```json
{
  "project_id": 12,
  "kind": "delay",
  "score": 0.72,
  "band": "High",
  "reasons": [
    {"feature": "funding_delay_days", "impact": 0.21},
    {"feature": "change_orders", "impact": 0.14}
  ],
  "model_version": "delay-rf-0.1"
}
```

`reasons` holds the top SHAP contributions (positive pushes risk up). Models must return a score and band in under one second.

## 5. Import file format

CSV or .xlsx with a header row. Required columns: `name, sector, region, budget, planned_start, planned_end`. Optional: `actual_end, actual_cost, change_orders, funding_delay_days, status`. Invalid rows are rejected with a reason and the rest are accepted. Quality is reported as validity, completeness and consistency percentages (Wang and Strong, 1996).

Column names are case-insensitive; unknown columns are ignored; blank cells use the field default. Maximum 5 MB. `POST /import/projects` returns `total_rows`, `accepted`, `rejected`, `quality` and `rejections` (each with `row`, `kind` and `reasons`; `row` 1 is the header). Quality is computed as:

| Measure | Definition |
|---|---|
| validity_pct | rows with no field-level error (bad sector, negative budget, bad date, empty name) / total rows |
| completeness_pct | filled cells in the six required columns / (total rows x 6) |
| consistency_pct | rows with no cross-field conflict (planned_end before planned_start, actual_end before planned_start, duplicate) / total rows |

## 6. Roles

| Role | Can |
|---|---|
| analyst | read everything, run what-if scenarios, export reports |
| admin | everything an analyst can, plus create, edit, delete and import projects, publish predictions, change roles |

## 7. Open items

- Ethel to confirm the `/summary` list above and the two `/reports` exports.
- Esther to define the `/scenarios/cost` request fields.
- Final risk band cut-offs (Jewel, Esther, Queen).
- ~~Whether a public de-identified dataset is used in addition to synthetic data.~~ Decided: no. Synthetic data (seed 23, 500 projects) is the only training data. The World Bank projects API (238 Ghana projects) has one closing date, no original or planned closing date, and no change orders, funding delay or actual cost, so it cannot show delay or overrun. The report must say models trained on synthetic data show the pipeline works, not real Ghanaian project performance.

## 7. Models (first version)

`python train_models.py` trains on completed projects and saves to `model_files/`; `python score_projects.py` stores a delay and a cost prediction for every planned or active project. Regularised logistic regression (`delay-logit-0.2`, `cost-logit-0.2`) plus a ridge regression for expected overrun, on sector, region, log budget, planned duration, change orders (no start date, because finished and unfinished projects start in different periods) and funding delay. Chosen by 5-fold cross-validation: they beat random forests and gradient boosting on this data (AUC about 0.78 delay, 0.77 cost). Reasons are SHAP contributions summed per feature. Data is 2000 synthetic projects (`python generate_data.py 2000 23`). Results show the pipeline works; they do not measure real-world accuracy.
