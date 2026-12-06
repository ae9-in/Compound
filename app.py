"""Local web UI server for the compound interest calculator.

Run with:
    python app.py
Then open http://localhost:8000 in your browser.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from typing import Any

from compound_interest import calculate_compound_interest

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Compound Interest Calculator</title>
  <style>
    :root {
      --bg: #0f172a;
      --surface: #1e293b;
      --surface-alt: #0b1324;
      --border: #334155;
      --text: #f8fafc;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --accent-hover: #0ea5e9;
      --principal: #6366f1;
      --contrib: #38bdf8;
      --interest: #22c55e;
      --danger: #f87171;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(circle at top right, #1e293b, var(--bg) 60%);
      color: var(--text);
      min-height: 100vh;
      padding: 2rem 1rem 3rem;
    }
    .container {
      max-width: 1080px;
      margin: 0 auto;
    }
    header {
      margin-bottom: 1.75rem;
    }
    header h1 {
      margin: 0 0 0.35rem;
      font-size: 1.85rem;
      font-weight: 700;
      letter-spacing: -0.02em;
    }
    header p {
      margin: 0;
      color: var(--muted);
      font-size: 0.95rem;
    }
    .layout {
      display: grid;
      grid-template-columns: 340px 1fr;
      gap: 1.5rem;
      align-items: start;
    }
    @media (max-width: 860px) {
      .layout { grid-template-columns: 1fr; }
    }
    .card {
      background: rgba(30, 41, 59, 0.9);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 1.35rem;
      box-shadow: 0 12px 30px rgba(0, 0, 0, 0.25);
    }
    .form-grid {
      display: grid;
      gap: 0.95rem;
    }
    label {
      display: block;
      font-size: 0.82rem;
      font-weight: 600;
      color: #cbd5e1;
      margin-bottom: 0.35rem;
    }
    input[type="number"], select {
      width: 100%;
      padding: 0.6rem 0.75rem;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--surface-alt);
      color: var(--text);
      font-size: 0.95rem;
      outline: none;
      transition: border-color 0.15s;
    }
    input[type="number"]:focus, select:focus {
      border-color: var(--accent);
    }
    .row-2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 0.75rem;
    }
    .checkbox-row {
      display: flex;
      align-items: center;
      gap: 0.55rem;
      font-size: 0.9rem;
      color: #cbd5e1;
      margin-top: 0.2rem;
    }
    .checkbox-row input {
      width: 16px;
      height: 16px;
      accent-color: var(--accent);
    }
    button {
      width: 100%;
      padding: 0.75rem 1rem;
      border: none;
      border-radius: 9px;
      background: var(--accent);
      color: #082f49;
      font-weight: 700;
      font-size: 0.98rem;
      cursor: pointer;
      transition: background 0.15s, transform 0.05s;
      margin-top: 0.25rem;
    }
    button:hover { background: var(--accent-hover); }
    button:active { transform: translateY(1px); }
    .error-banner {
      display: none;
      margin-top: 0.85rem;
      padding: 0.7rem 0.85rem;
      border-radius: 8px;
      background: rgba(248, 113, 113, 0.12);
      border: 1px solid rgba(248, 113, 113, 0.45);
      color: #fecaca;
      font-size: 0.88rem;
    }
    .stats {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 0.9rem;
      margin-bottom: 1.25rem;
    }
    .stat {
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 0.9rem 1rem;
    }
    .stat-label {
      font-size: 0.78rem;
      color: var(--muted);
      margin-bottom: 0.25rem;
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }
    .stat-value {
      font-size: 1.32rem;
      font-weight: 700;
    }
    .stat-value.highlight { color: var(--interest); }
    .chart-wrap {
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1rem;
      margin-bottom: 1.25rem;
    }
    .chart-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 0.5rem;
      margin-bottom: 0.75rem;
    }
    .chart-title {
      font-size: 0.92rem;
      font-weight: 600;
    }
    .legend {
      display: flex;
      gap: 0.9rem;
      font-size: 0.78rem;
      color: var(--muted);
    }
    .legend span {
      display: inline-flex;
      align-items: center;
      gap: 0.35rem;
    }
    .dot {
      width: 10px;
      height: 10px;
      border-radius: 3px;
      display: inline-block;
    }
    .bars {
      display: flex;
      align-items: flex-end;
      gap: 6px;
      height: 170px;
      padding-top: 10px;
      overflow-x: auto;
    }
    .bar-col {
      flex: 1 1 24px;
      min-width: 22px;
      display: flex;
      flex-direction: column;
      align-items: center;
      height: 100%;
      justify-content: flex-end;
    }
    .bar-stack {
      width: 100%;
      max-width: 34px;
      display: flex;
      flex-direction: column-reverse;
      border-radius: 4px 4px 0 0;
      overflow: hidden;
      background: #1e293b;
    }
    .bar-seg { width: 100%; transition: height 0.25s ease; }
    .bar-label {
      margin-top: 0.35rem;
      font-size: 0.72rem;
      color: var(--muted);
    }
    .table-wrap {
      overflow-x: auto;
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--surface-alt);
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.88rem;
      text-align: right;
    }
    th, td {
      padding: 0.65rem 0.85rem;
      border-bottom: 1px solid #1e293b;
    }
    th {
      background: rgba(15, 23, 42, 0.8);
      color: #cbd5e1;
      font-weight: 600;
      position: sticky;
      top: 0;
    }
    th:first-child, td:first-child { text-align: left; }
    tr:last-child td { border-bottom: none; }
    .formula-note {
      margin-top: 1rem;
      font-size: 0.8rem;
      color: var(--muted);
    }
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>Compound Interest Calculator</h1>
      <p>Model lump-sum growth and recurring contributions across daily, monthly, quarterly, or annual compounding.</p>
    </header>

    <div class="layout">
      <section class="card">
        <form id="calc-form" class="form-grid" novalidate>
          <div>
            <label for="principal">Initial Principal ($)</label>
            <input id="principal" name="principal" type="number" min="0" step="any" value="5000" required />
          </div>

          <div class="row-2">
            <div>
              <label for="annual_rate_pct">Annual Rate (%)</label>
              <input id="annual_rate_pct" name="annual_rate_pct" type="number" min="0" step="any" value="6" required />
            </div>
            <div>
              <label for="years">Years</label>
              <input id="years" name="years" type="number" min="0" step="any" value="10" required />
            </div>
          </div>

          <div>
            <label for="compounding_frequency">Compounding Frequency</label>
            <select id="compounding_frequency" name="compounding_frequency">
              <option value="daily">Daily (365/yr)</option>
              <option value="monthly" selected>Monthly (12/yr)</option>
              <option value="quarterly">Quarterly (4/yr)</option>
              <option value="annually">Annually (1/yr)</option>
            </select>
          </div>

          <div>
            <label for="contribution">Periodic Contribution ($)</label>
            <input id="contribution" name="contribution" type="number" min="0" step="any" value="200" required />
          </div>

          <div class="row-2">
            <div>
              <label for="contribution_frequency">Contribution Freq</label>
              <select id="contribution_frequency" name="contribution_frequency">
                <option value="matching" selected>Matching</option>
                <option value="daily">Daily</option>
                <option value="monthly">Monthly</option>
                <option value="quarterly">Quarterly</option>
                <option value="annually">Annually</option>
              </select>
            </div>
            <div>
              <label for="contribution_timing">Timing</label>
              <select id="contribution_timing" name="contribution_timing">
                <option value="end" selected>End of period</option>
                <option value="start">Start of period</option>
              </select>
            </div>
          </div>

          <label class="checkbox-row">
            <input id="include_breakdown" name="include_breakdown" type="checkbox" checked />
            Show year-by-year breakdown table
          </label>

          <button type="submit">Calculate</button>
          <div id="error-box" class="error-banner" role="alert"></div>
        </form>
        <p class="formula-note">
          Formula: <code>A = P(1 + r/n)^(nt)</code> extended with periodic contributions at effective rate <code>(1 + r/n)^(n/m) - 1</code>.
        </p>
      </section>

      <section class="card">
        <div class="stats">
          <div class="stat">
            <div class="stat-label">Final Balance</div>
            <div id="stat-final" class="stat-value highlight">$0.00</div>
          </div>
          <div class="stat">
            <div class="stat-label">Initial Principal</div>
            <div id="stat-principal" class="stat-value">$0.00</div>
          </div>
          <div class="stat">
            <div class="stat-label">Total Contributions</div>
            <div id="stat-contrib" class="stat-value">$0.00</div>
          </div>
          <div class="stat">
            <div class="stat-label">Total Interest</div>
            <div id="stat-interest" class="stat-value">$0.00</div>
          </div>
        </div>

        <div id="chart-section" class="chart-wrap">
          <div class="chart-header">
            <span class="chart-title">Growth Breakdown by Year</span>
            <div class="legend">
              <span><i class="dot" style="background: var(--principal);"></i> Principal</span>
              <span><i class="dot" style="background: var(--contrib);"></i> Contributions</span>
              <span><i class="dot" style="background: var(--interest);"></i> Interest</span>
            </div>
          </div>
          <div id="bars" class="bars"></div>
        </div>

        <div id="table-section" class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Year</th>
                <th>Start Balance</th>
                <th>Contributions</th>
                <th>Interest Earned</th>
                <th>End Balance</th>
              </tr>
            </thead>
            <tbody id="breakdown-body"></tbody>
          </table>
        </div>
      </section>
    </div>
  </div>

  <script>
    const fmt = (n) => new Intl.NumberFormat("en-US", {
      style: "currency",
      currency: "USD",
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(n);

    const form = document.getElementById("calc-form");
    const errorBox = document.getElementById("error-box");

    function renderBars(breakdown, principal) {
      const container = document.getElementById("bars");
      container.innerHTML = "";
      if (!breakdown || breakdown.length === 0) {
        document.getElementById("chart-section").style.display = "none";
        return;
      }
      document.getElementById("chart-section").style.display = "block";
      const maxBalance = Math.max(...breakdown.map((r) => r.ending_balance), 1);

      for (const row of breakdown) {
        const col = document.createElement("div");
        col.className = "bar-col";
        col.title = `Year ${row.year}: ${fmt(row.ending_balance)}`;

        const stack = document.createElement("div");
        stack.className = "bar-stack";
        const totalHeightPct = (row.ending_balance / maxBalance) * 100;
        stack.style.height = `${Math.max(totalHeightPct, 2)}%`;

        const total = Math.max(row.ending_balance, 1e-9);
        const pPct = (principal / total) * 100;
        const cPct = (row.cumulative_contributions / total) * 100;
        const iPct = Math.max(0, 100 - pPct - cPct);

        const segP = document.createElement("div");
        segP.className = "bar-seg";
        segP.style.height = `${pPct}%`;
        segP.style.background = "var(--principal)";

        const segC = document.createElement("div");
        segC.className = "bar-seg";
        segC.style.height = `${cPct}%`;
        segC.style.background = "var(--contrib)";

        const segI = document.createElement("div");
        segI.className = "bar-seg";
        segI.style.height = `${iPct}%`;
        segI.style.background = "var(--interest)";

        stack.append(segP, segC, segI);

        const lbl = document.createElement("div");
        lbl.className = "bar-label";
        lbl.textContent = String(row.year);

        col.append(stack, lbl);
        container.appendChild(col);
      }
    }

    function renderTable(breakdown) {
      const tableSection = document.getElementById("table-section");
      const tbody = document.getElementById("breakdown-body");
      tbody.innerHTML = "";

      if (!breakdown || breakdown.length === 0) {
        tableSection.style.display = "none";
        return;
      }
      tableSection.style.display = "block";

      for (const row of breakdown) {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td>${row.year}</td>
          <td>${fmt(row.starting_balance)}</td>
          <td>${fmt(row.contributions)}</td>
          <td>${fmt(row.interest_earned)}</td>
          <td><strong>${fmt(row.ending_balance)}</strong></td>
        `;
        tbody.appendChild(tr);
      }
    }

    async function runCalculation() {
      errorBox.style.display = "none";
      const payload = {
        principal: parseFloat(document.getElementById("principal").value),
        annual_rate: parseFloat(document.getElementById("annual_rate_pct").value) / 100,
        compounding_frequency: document.getElementById("compounding_frequency").value,
        years: parseFloat(document.getElementById("years").value),
        contribution: parseFloat(document.getElementById("contribution").value),
        contribution_frequency: document.getElementById("contribution_frequency").value,
        contribution_timing: document.getElementById("contribution_timing").value,
        include_breakdown: document.getElementById("include_breakdown").checked,
      };

      try {
        const res = await fetch("/api/calculate", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
        });
        const data = await res.json();
        if (!res.ok) {
          errorBox.textContent = data.error || "Invalid input.";
          errorBox.style.display = "block";
          return;
        }
        document.getElementById("stat-final").textContent = fmt(data.final_balance);
        document.getElementById("stat-principal").textContent = fmt(data.principal);
        document.getElementById("stat-contrib").textContent = fmt(data.total_contributions);
        document.getElementById("stat-interest").textContent = fmt(data.total_interest);

        renderBars(data.breakdown, data.principal);
        renderTable(data.breakdown);
      } catch (err) {
        errorBox.textContent = "Failed to reach local server.";
        errorBox.style.display = "block";
      }
    }

    form.addEventListener("submit", (e) => {
      e.preventDefault();
      runCalculation();
    });

    runCalculation();
  </script>
</body>
</html>
"""


def _handle_calculate_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate and execute a calculation request from JSON payload."""
    result = calculate_compound_interest(
        principal=payload.get("principal", 0.0),
        annual_rate=payload.get("annual_rate", 0.0),
        compounding_frequency=payload.get("compounding_frequency", "monthly"),
        years=payload.get("years", 1.0),
        contribution=payload.get("contribution", 0.0),
        contribution_frequency=payload.get("contribution_frequency", "matching"),
        contribution_timing=payload.get("contribution_timing", "end"),
        include_breakdown=bool(payload.get("include_breakdown", True)),
    )
    return asdict(result)


class CompoundInterestHandler(BaseHTTPRequestHandler):
    """HTTP request handler serving the calculator UI and JSON API."""

    def _send_json(self, status: int, data: dict[str, Any]) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/healthz":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return
        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path != "/api/calculate":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            payload = json.loads(raw.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("JSON body must be an object.")
            data = _handle_calculate_payload(payload)
            self._send_json(HTTPStatus.OK, data)
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})

    def log_message(self, format: str, *args: Any) -> None:
        # Suppress default noisy stderr logging per request.
        return


def serve(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start the local HTTP server."""
    server = ThreadingHTTPServer((host, port), CompoundInterestHandler)
    print(f"Compound Interest Calculator running at http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    env_port = os.environ.get("PORT")
    default_host = "0.0.0.0" if env_port is not None else "127.0.0.1"
    default_port = int(env_port) if env_port is not None else 8000

    parser = argparse.ArgumentParser(description="Run Compound Interest Calculator web UI.")
    parser.add_argument("--host", default=default_host)
    parser.add_argument("--port", type=int, default=default_port)
    args = parser.parse_args()
    serve(host=args.host, port=args.port)
