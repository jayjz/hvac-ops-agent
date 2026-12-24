# HVAC OpsForge

**Multi-agent operations co-pilot for HVAC and trade service teams.**

Turns fragmented service operations data into a usable dispatch baseline. A lead architect agent coordinates specialists for inventory forecasting, scheduling, accounts receivable follow-up, and operational risk analysis — with explicit human review before action.

Originally built for the **Google Cloud Rapid Agent Hackathon 2026**. This is a recovery-stage, read-only demonstration. It runs an explicit synthetic fixture or an explicitly selected Mongo read, labels source availability, and produces proposals only.

**Not a production system.** It is a working demonstration of multi-agent ops workflows grounded in real HVAC constraints.

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](https://opensource.org/licenses/MIT)

No hosted instance is asserted by this repository. Run the local, read-only
demo using the verified startup path below.

---

## Try the Demo (no Mongo required)

```bash
git clone https://github.com/jayjz/hvac-ops-agent.git
cd hvac-ops-agent

python -m venv venv
# Windows: .\venv\Scripts\Activate.ps1
source venv/bin/activate

pip install -r requirements.lock
streamlit run app.py
```

1. The demo defaults to the synthetic fixture at `memory/demo_data.json`. The **Enable Live MongoDB Pipeline** toggle is hidden unless `THERMALLEDGER_ENABLE_LIVE_MONGO=1` is set.
2. Click **Execute Multi-Agent Dispatch**.
3. Review the explicit provenance and read-only proposals.

### ThermalLedger UI and hosting note

- The Streamlit UI is branded **ThermalLedger** (Concept 3). Start it with `streamlit run app.py`; `app.py` is the only Streamlit entry point.
- The public demo is synthetic-only. The **Enable Live MongoDB Pipeline** toggle is hidden unless the operator sets `THERMALLEDGER_ENABLE_LIVE_MONGO=1`. The header badge always reflects the result's `source_provenance`, including a visible warning when a live source is unavailable.
- `Dockerfile` (line 34) starts the FastAPI service with `uvicorn api.main:app`, **not** Streamlit. To host the Streamlit UI in a container or on a host that runs a persistent process, override the start command with `streamlit run app.py --server.address 0.0.0.0 --server.port $PORT`. Streamlit needs a long-running server process; it is not a static site and does not run as a Vercel serverless function. No hosted instance is claimed here.

The fixture is not live operational data. Jobs without explicit part requirements are reported as **unknown**, not ready. This M0 path does not place orders, send reminders, synchronize QuickBooks, or measure ROI, savings, downtime, or route efficiency.

---

## What it does

- Coordinates a multi-agent workflow from business goals to operating plan
- Builds a requirements register from uploaded artifacts or synthetic HVAC scope
- Flags delivery, procurement, controls, budget, scheduling, and AR risks
- Produces a deterministic fixture task sequence and critical-path summary
- Identifies overdue invoices as read-only follow-up proposals
- Exports report packages, Markdown summaries, CSV tables, and risk charts
- Keeps synthetic fixture, available live Mongo, and unavailable live Mongo distinct

### Technician Dispatch view

After a run, the **Technician Dispatch** tab displays the fixture-derived
baseline and can export offline JSON. It is not a verified technician-departure
workflow or a record of live vehicle inventory.

Related focused tool: **[truck-ready-hvac](https://github.com/jayjz/truck-ready-hvac)** — pure pre-departure parts checklist engine with offline JSON/PDF export.

---

## Architecture (high level)

```
Streamlit Dashboard
        |
        v
Lead Architect Agent
        |
        +-- Inventory Forecaster
        +-- Risk Assessor
        +-- Scheduler Optimizer
        +-- AR Collector
        |
        v
Explicitly selected Mongo source or synthetic fixture
        |
        v
Executive report + exports + AR review queue
```

Human-in-the-loop is required for irreversible actions.

---

## Tech Stack

- **Frontend:** Streamlit dashboard
- **Agents:** Lead architect + inventory / risk / scheduling / AR specialists
- **Data:** explicitly selected Mongo read or synthetic fixture
- **Analysis:** Pandas, Matplotlib
- **Deployment:** Docker Compose support

---

## Recovery Status

M0.1 establishes a deterministic, read-only baseline with explicit source,
assessment, readiness, and action status. It does not establish live Mongo
reliability, technician departure readiness, purchases, messages, QuickBooks
synchronization, routing optimization, or hosted-demo availability. See
`docs/CLAIMS.md` for executed evidence and limitations.

---

## License

MIT. See [LICENSE](LICENSE).
