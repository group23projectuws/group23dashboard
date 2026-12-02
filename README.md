# Group 23 Project Analytics

Vue 3 dashboard over a FastAPI back end. Data is synthetic (seeded), so it shows how the system works, not how real projects performed.

## Run it

Back end (port 8010; port 8000 is often taken):

    cd backend
    ../.venv/bin/alembic upgrade head          # first time only
    ../.venv/bin/python generate_data.py 2000 23   # first time only
    ../.venv/bin/python train_models.py            # first time only
    ../.venv/bin/python score_projects.py          # first time only
    ../.venv/bin/python seed_admin.py you@example.com 'password'   # first time only
    ../.venv/bin/python -m uvicorn app.main:app --port 8010

Front end (separate terminal; set `G23_API` if the API is on another port):

    cd frontend
    npm install        # first time only
    npm run dev        # open the address Vite prints (usually http://localhost:5173)

Tests: `cd backend && ../.venv/bin/python -m pytest`

Docs: `docs/api-contract.md`, `docs/er-diagram.md`.
