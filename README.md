# Dexbetic

A small self-hosted dashboard that puts Dexcom G7 glucose readings and Carbetic meal logs on one timeline,
so you don't have to switch between apps to see how a meal affected glucose.

**Informational only. Dexbetic does not calculate or recommend insulin doses.**

## What it does
- Shows glucose readings as a chart, with meals marked on the same timeline.
- For each meal, summarises the glucose response over the following hours: starting value, peak, rise,
  and minutes to peak.
- Imports meals from a Carbetic CSV export and glucose history from a Dexcom Clarity CSV export.
  Re-importing the same file is safe (duplicates are skipped).
- Can optionally read live glucose through Dexcom Share.
- Includes a demo mode with generated glucose data, so you can try it without a Dexcom account.

## Stack
- Backend: Python, FastAPI, SQLite (`app/`)
- Frontend: Svelte 5 + Vite (`frontend/`), plus an earlier plain-HTML page (`static/index.html`)
- Tests: pytest (`tests/`)

## Run with Docker
    DEMO=1 docker compose up --build     # demo data, then open http://localhost:8000
    docker compose up --build            # real data: import your CSV files on the page

Data is stored in a Docker volume (`docker compose down -v` deletes it).

## Run without Docker
    pip install -r requirements.txt
    DEMO=1 uvicorn app.main:app --reload
    # live Dexcom Share instead of demo data (EU accounts use region "ous"):
    DEXCOM_USER=... DEXCOM_PASS=... DEXCOM_REGION=ous uvicorn app.main:app

    cd frontend && npm install
    npm run dev      # http://localhost:5173, proxies /api to FastAPI on :8000
    npm run build    # writes to ../static, served by FastAPI at http://localhost:8000

Credentials are read from environment variables only. Never commit them.

## Importing data
- **Carbetic:** Analysis -> Create report -> switch on "Also export CSV". Then use "Import Carbetic CSV"
  on the dashboard. Carbs come from `net_g` (falling back to `total_g`); rows with `counted=false` are skipped.
- **Dexcom Clarity:** export a CSV from Clarity on the web, then use "Import Dexcom Clarity CSV".
  Only glucose readings are read; mmol/L files are converted to mg/dL.

## Optional: protecting write endpoints
Set `MEAL_TOKEN` to require an `X-Token` header on POST endpoints. The web page does not send this token,
so leave it unset when you only use the dashboard on your own computer.

## Notes
- Carb values from Carbetic are AI-based estimates.
- The app is meant to run locally or on a private network, not on the open internet.
