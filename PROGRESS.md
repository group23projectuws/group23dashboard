# Group 23 Project Analytics: Progress

Last updated: 2026-10-22. See `README.md` for run steps and `docs/api-contract.md` for the API contract.

## Where we are

Working end to end: synthetic data, models, scoring, API, Vue dashboard, admin screens. 82 backend tests pass. There are no front-end tests.

## Decisions

- **Synthetic data only.** 2000 projects, seed 23 (`python generate_data.py 2000 23`). Real data matching our schema (change orders, funding delay, actual cost and end date) is not public.
- **World Bank Ghana set rejected.** The projects API returns 238 Ghana projects, but with a single closing date, no original or planned date, and none of the other fields. It cannot show delay or overrun, so we dropped it. Not importing it avoids presenting made-up data as real.
- **No email to the IGC memo author.** Decided to skip it.
- **Everyone uses one shared PC**, so nobody needs to regenerate data or retrain.

## What exists

| Area | Where | Notes |
|---|---|---|
| Data generator | `backend/app/synthetic.py`, `generate_data.py` | Seeded; patterns are assumptions from the cited literature |
| Database | `backend/g23.db` | 2000 projects: 1215 completed, 453 active, 256 planned, 76 cancelled; 709 unfinished projects have predictions |
| Auth | `backend/app/routers/auth.py` | JWT login and register; roles analyst and admin; last admin cannot be demoted |
| Projects, import | `routers/projects.py`, `importer.py` | CRUD (admin), CSV/Excel import with rejection report and quality % |
| Summary, reports | `routers/summary.py`, `reports.py` | KPIs, by sector/region/year, at-risk list, Excel and PDF |
| Models | `backend/app/ml/`, `train_models.py`, `score_projects.py` | Logistic regression, `delay-logit-0.2` and `cost-logit-0.2`, plus ridge for expected overrun; SHAP reasons |
| What-if | `routers/scenarios.py` | `POST /api/scenarios/cost` (request shape awaiting Esther's sign-off) |
| Dashboard | `frontend/` (Vue 3 + Vite) | Login, dashboard, projects, project page with what-if, import, new/edit/delete project, users |

## Model results (25% holdout, synthetic data)

| | Delay | Cost overrun |
|---|---|---|
| AUC | 0.82 | 0.81 |
| Accuracy | 0.74 | 0.76 |
| Accuracy of always guessing the common class | 0.57 | 0.65 |
| Random forest AUC (comparison) | 0.80 | 0.74 |

Chosen by 5-fold cross-validation. The start-date features were dropped because finished and unfinished projects start in different periods, so a date feature would extrapolate. About 0.8 AUC is close to the ceiling, because the generator adds noise on purpose.

**The report must say:** these models recover the patterns we put into the generator. High accuracy shows the pipeline works, not real Ghanaian project performance.

## Gotchas on this machine

- Ports 8000 and 5173 are taken by an unrelated Laravel app. Our API runs on **8010**, and `frontend/vite.config.js` proxies to it (override with `G23_API`). Vite picks the next free port (for example 5174).
- The existing admin `admin@g23.test` has an unknown password. Do not reset it. Create your own: `cd backend && ../.venv/bin/python seed_admin.py you@example.com 'password'`.
- Port and login testing was done on a scratch copy of the database, not `g23.db`.

## Still open

- Report writing (data and limitations sections). Being handled by someone else. Wording is in `docs/api-contract.md`.
- Esther to confirm the `/scenarios/cost` request fields.
- Jewel, Esther and Queen to agree the final risk-band cut-offs (starting values 0.33 and 0.66).
- Hand-test in the browser: Import page, Excel/PDF downloads, project list, analyst versus admin.
- Front-end tests, if the assignment needs them.
- Many top at-risk scores show 100%, because the logistic model is very confident at extreme inputs. Could be calibrated if it looks odd in the demo.

## How to run

See `README.md`. In short: API with `python -m uvicorn app.main:app --port 8010` from `backend/`, front end with `npm run dev` from `frontend/`, tests with `python -m pytest` from `backend/`.
