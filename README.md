# NextPath AI — Location Intelligence Dashboard

A local-first React/Vite dashboard backed by a **Flask REST API**, SQLite visit history, a scikit-learn Random Forest classifier and a first-order Markov transition model. The existing six-page UI is retained.

## Requirements
- Windows 11, PowerShell 5.1 or PowerShell 7
- Python 3.10+ (Python 3.12 recommended; 3.13 is supported by current scikit-learn releases)
- Node.js 20+ and npm
- Internet for initial package installation and OpenStreetMap map tiles

## Exact Windows PowerShell setup

Extract the ZIP, then open PowerShell in the extracted `NextPath_AI_Dashboard` directory.

### 1. Install backend dependencies

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r backend/requirements.txt
```

If PowerShell blocks activation for this terminal, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` and activate again.

### 2. Seed 24 synthetic BMSCE-area test visits

```powershell
py backend/seed_test_visits.py
```

The seeder is repeat-safe: repeated runs skip the same deterministic IDs. It does not delete or overwrite personal rows. To recreate only its own demo rows:

```powershell
py backend/seed_test_visits.py --reset
py backend/seed_test_visits.py
```

All demo notes are labelled `SYNTHETIC DEMO EVENT`; they are test data, not claims of actual personal visits. The database is created at `backend/nextpath.sqlite3`. Set `$env:NEXTPATH_DB` before launching the backend to use a different SQLite file.

### 3. Start Flask backend

In the same activated PowerShell terminal:

```powershell
py backend/app.py
```

API: `http://127.0.0.1:5000`. Keep this terminal running.

### 4. Start frontend

Open a second PowerShell terminal in the same project directory:

```powershell
npm install
npm run dev
```

Open `http://localhost:5173`. Browser GPS works on localhost after permission is granted. Do not use an ordinary remote HTTP origin for browser geolocation; use localhost or HTTPS.

### 5. Run automated tests and production build

Open another terminal, activate `.venv`, and run:

```powershell
.\.venv\Scripts\Activate.ps1
py -m unittest discover -s backend -p "test_*.py" -v
npm run build
```

### 6. Quick live API checks

With the backend running:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
Invoke-RestMethod http://127.0.0.1:5000/api/history
Invoke-RestMethod http://127.0.0.1:5000/api/models
Invoke-RestMethod http://127.0.0.1:5000/api/analytics
$body = @{ place='Bugle Rock Park'; category='Park & recreation'; at=(Get-Date).ToString('o'); lat=12.94214; lng=77.56925; duration=30; notes='Manual API smoke test' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/api/visits -ContentType 'application/json' -Body $body
$prediction = @{ location=@(12.94152,77.56591); top_k=5; at=(Get-Date).ToString('o') } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/api/predict -ContentType 'application/json' -Body $prediction
```

## ML behaviour and evaluation

- **Random Forest:** `RandomForestClassifier` fits actual saved catalogue visit history. It needs at least five catalogue visits across at least two distinct destinations. Training examples use only information available before each historical visit; the target visit's own GPS is not used as its starting location.
- **Markov Chain:** first-order transition counts are learned from chronologically adjacent saved visits. No observed transition means no trained prediction.
- **Evaluation:** both models share a chronological 80/20 split (earliest records train, latest records test). Top-1 and Top-3 are calculated from ranked predictions on held-out visits. The model is not trained on the held-out portion. Metrics are null when evidence is insufficient.
- Recommendation `confidence` is a ranking score, not a calibrated probability. The Random Forest model predicts among the backend destination catalogue; custom destinations are still stored and shown in history but are not classifier labels until added to that catalogue.

## Included destination catalogue and coordinate notes

The seeded set spans BMS College of Engineering and campus buildings, the Nescafe canteen, nearby restaurants/snack stops, library/community locations, temples/landmarks and parks. The exact point-coordinate evidence available for several core landmarks is recorded in `backend/COORDINATE_SOURCES.md`. For other named shops/buildings, the file distinguishes map-point approximations from independently documented coordinates; verify an exact venue entrance in OpenStreetMap before using it for navigation. The dataset is synthetic and must not be represented as verified user GPS history.

Useful coordinate references:
- BMSCE-published GPS overlay for Nescafe Canteen and PG Block: https://bmsce.ac.in/reports/IT/Report_on_prashamsa-2023.pdf
- BMS College of Engineering OpenStreetMap-derived map listing: https://mapcarta.com/W172845845
- Platinum Jubilee Academic Block OpenStreetMap-derived map listing: https://mapcarta.com/W232499237
- Nearby Bugle Rock / BMS area map context: https://mapcarta.com/W162389318
- Official BMSCE address: https://bmsce.ac.in/home/Contact-us

## API reference

| Method | Route | Description |
|---|---|---|
| GET | `/api/health` | API, SQLite and ML availability |
| GET | `/api/history` | Visits, newest first |
| POST | `/api/visits` | Add a validated visit |
| PUT | `/api/visits/{id}` | Update a visit |
| DELETE | `/api/visits/{id}` | Delete one visit |
| DELETE | `/api/history` | Clear all visit history (destructive) |
| GET | `/api/models` | Model predictions and chronological evaluation |
| POST | `/api/predict` | Predict with optional GPS and timestamp |
| POST | `/api/recommendations` | Compatibility recommendation endpoint |
| GET | `/api/analytics` | Counts, frequencies and evaluation |
| POST | `/api/sync` | Idempotent legacy-history import |

## Data safety

The seeder never clears user records. `--reset` deletes only rows whose IDs start with `nextpath-demo-`. The Settings page's Delete history action is intentionally destructive and deletes every row; use it only when that is what you want. Keep a backup of `backend/nextpath.sqlite3` before manually changing database files.

## Troubleshooting

- Backend import error for Flask/scikit-learn: activate `.venv` and run `py -m pip install -r backend/requirements.txt`.
- Port 5000 is busy: set `$env:PORT='5001'` before `py backend/app.py` and set `$env:VITE_API_URL='http://127.0.0.1:5001'` before starting Vite.
- Map tiles blank: check internet connectivity; Leaflet uses OpenStreetMap tile servers.
- GPS unavailable: grant location permission and use `http://localhost:5173` or `http://127.0.0.1:5173`.
