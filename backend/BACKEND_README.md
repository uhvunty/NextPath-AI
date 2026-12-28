# NextPath AI Flask backend

Flask REST API, SQLite persistence, scikit-learn Random Forest, and first-order Markov transition model.

From the project root, activate the virtual environment and install dependencies:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r backend/requirements.txt
py backend/seed_test_visits.py
py backend/app.py
```

The API listens at `http://127.0.0.1:5000`; SQLite is created at `backend/nextpath.sqlite3` unless `NEXTPATH_DB` overrides it.

## Routes
- `GET /api/health`
- `GET /api/history`
- `POST /api/visits`
- `PUT /api/visits/{id}`
- `DELETE /api/visits/{id}`
- `DELETE /api/history`
- `GET /api/models`
- `POST /api/predict`
- `GET /api/analytics`
- `POST /api/sync`
- `POST /api/recommendations`

## Models and evaluation
Random Forest is fit from saved catalogue visits (at least five visits across at least two destinations). Markov learns first-order transitions from consecutive saved visits. Both are evaluated on a fixed chronological 80/20 split. The training set is not expanded with held-out targets. Metrics include Top-1 accuracy, Top-3 hit rate, mean reciprocal rank (MRR), coverage and evaluated count. Unavailable metrics remain null; there are no hardcoded or mock scores. See the root README and `COORDINATE_SOURCES.md` for complete setup and data notes.
