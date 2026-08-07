# HVAC OpsForge

**Multi-agent operations co-pilot for HVAC and trade service teams.**

Turns fragmented service operations data into a usable dispatch baseline. A lead architect agent coordinates specialists for inventory forecasting, scheduling, accounts receivable follow-up, and operational risk analysis — with explicit human review before action.

Originally built for the **Google Cloud Rapid Agent Hackathon 2026**. This is a **Phase 1 demo** with a polished Streamlit interface, robust synthetic data fallback, optional Live MongoDB, agent trace visibility, AR approval controls, and exportable reports.

**Not a production system.** It is a working demonstration of multi-agent ops workflows grounded in real HVAC constraints.

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](https://opensource.org/licenses/MIT)

Live demo (when available): https://hvacforge.streamlit.app/

---

## Try the Demo (no Mongo required)

```bash
git clone https://github.com/jayjz/hvac-ops-agent.git
cd hvac-ops-agent

python -m venv venv
# Windows: .\venv\Scripts\Activate.ps1
source venv/bin/activate

pip install -r requirements.txt
streamlit run streamlit_app.py
```

1. Leave **Live Mongo** disabled for the instant synthetic demo.
2. Click **Use Synthetic HVAC Data** / **Load Demo Company**.
3. Click **Run Multi-Agent Dispatch**.
4. Review KPI metrics, agent trace, dispatch board, inventory, AR queue, and exports.

---

## What it does

- Coordinates a multi-agent workflow from business goals to operating plan
- Builds a requirements register from uploaded artifacts or synthetic HVAC scope
- Flags delivery, procurement, controls, budget, scheduling, and AR risks
- Produces an optimized schedule baseline and critical path summary
- Identifies overdue invoices and supports approve/reject review
- Exports report packages, Markdown summaries, CSV tables, and risk charts
- Uses Live MongoDB when available and a deterministic synthetic fallback when not

### Technician Dispatch view

After a run, open the **Technician Dispatch** tab for a field-oriented workflow: prioritized stops, staged parts checklist, field risks, and **Export Offline JSON** for zero-signal use.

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
MongoDB (optional)  or  Synthetic Fallback
        |
        v
Executive report + exports + AR review queue
```

Human-in-the-loop is required for irreversible actions.

---

## Tech Stack

- **Frontend:** Streamlit dashboard
- **Agents:** Lead architect + inventory / risk / scheduling / AR specialists
- **Data:** MongoDB live mode + synthetic fallback
- **Analysis:** Pandas, Matplotlib, PuLP
- **Deployment:** Docker Compose support

---

## Phase 1 Status

**Done:** Polished Streamlit demo, Live Mongo healthcheck, synthetic fallback, agent trace, AR approval controls, export grouping, technician dispatch view, offline JSON export path.

**Next:** Richer seeded demo data, hosted demo reliability, deeper Mongo writeback, expanded technician optimization.

---

## License

MIT. See [LICENSE](LICENSE).
