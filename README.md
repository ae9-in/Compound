# Compound Interest Calculator

A Python compound interest calculator library, CLI, and zero-dependency web UI.

## Features
- Daily, monthly, quarterly, and annual compounding (`A = P(1 + r/n)^(nt)`).
- Recurring contributions (`matching`, `daily`, `monthly`, `quarterly`, or `annually`) at the start or end of each period.
- Fractional years, zero interest rate support, input validation, and year-by-year breakdown tables.
- Interactive web UI with a stacked Principal / Contributions / Interest chart.

## Run Locally
Start the web UI:
```bash
python app.py
```
Then open `http://127.0.0.1:8000`.

Run the CLI or unit tests:
```bash
python compound_interest.py --demo
python -m unittest -v test_compound_interest.py
```

## Deploy to Render
This repository includes a `render.yaml` Blueprint:
1. Push this repository to GitHub.
2. In Render, choose **New + -> Blueprint** and connect the GitHub repository (`render.yaml` sets `buildCommand: pip install -r requirements.txt`, `startCommand: python app.py`, and `healthCheckPath: /healthz`).
3. If deploying manually as a **Web Service** instead of a Blueprint, set:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python app.py`
   - **Health Check Path:** `/healthz`

## Keep-Alive Pinger (Every 10 Minutes)
Render free web services spin down after 15 minutes of inactivity. Two options are included:

1. **GitHub Actions (cloud, runs 24/7):**
   - In your GitHub repo, go to **Settings -> Secrets and variables -> Actions -> Variables**.
   - Add a repository variable named `RENDER_URL` set to your Render URL (e.g., `https://compound-interest-calculator.onrender.com`).
   - The workflow in `.github/workflows/keep-alive.yml` pings `/healthz` every 10 minutes (`*/10 * * * *`).
2. **Standalone Python script:**
   ```bash
   python pinger.py https://your-app.onrender.com --interval 600
   ```
   *(Pass `--once` to send a single ping and exit.)*
