# FinOpsFlow — Final Demo & Video Walkthrough Script (3–4 Minutes)

## 1. Pre-Demo Checklist
Run these once before recording or presenting:
```cmd
cd "D:\Infotact Solution\Finops"
.venv\Scripts\activate
python -m src.pipeline.run_all
python -m src.benchmarks.benchmark_10m --rows 10000000
python -m src.analytics.evaluate_model
pytest -v
```
Then start Backend (Terminal 1) and Frontend (Terminal 2):
- Terminal 1: `uvicorn src.api.app:app --port 8000`
- Terminal 2: `cd frontend && npm.cmd run dev`
- Open Browser: `http://localhost:5173` and `http://127.0.0.1:8000/docs`

---

## 2. Walkthrough Flow & Talking Points

### Minute 0:00 – 0:45 | Problem & Architecture
- *"Hi everyone, I'm Sai Pavan, Data Associate L1 Intern at Infotact Solutions. Today I'm presenting **FinOpsFlow**, our Cloud Cost Intelligence & Unit Economics Engine."*
- Show `docs/architecture.md` (or Slide 4): *"Enterprises using both AWS and Azure get millions of rows in incompatible formats. FinOpsFlow standardizes them into FOCUS 1.0, loads them into DuckDB, models Unit Economics in dbt, detects anomalies with Isolation Forest, and visualizes everything in React."*

### Minute 0:45 – 1:45 | Pipeline, 10M Benchmark & Automated Tests
- Show terminal output of `python -m src.focus.audit_focus`: *"AWS EC2 and Azure VMs normalize into the exact same 22-column FOCUS 1.0 schema."*
- Highlight `docs/benchmark_results.md`: *"Querying `SUM(EffectiveCost)` grouped by month over 10 million rows runs in 327.3 ms — over 3x faster than the 1-second target."*
- Highlight `dbt test` (33/33 passed) and `pytest` (all passing).

### Minute 1:45 – 3:15 | Live React Dashboard Demo (`http://localhost:5173`)
- Walk top-to-bottom:
  1. **KPI Cards:** Point out Total Effective Spend, Commitment Savings, Avg Cost / Active User, Avg Cost / Premium User, and Cost Spike Anomalies.
  2. **5-Level Sankey Diagram:** Trace spend from Total Cloud Spend → AWS/Azure → Business Units → Services → Cost per Unit pools.
  3. **Waterfall & Daily Trend:** Toggle the **Cloud Provider** and **Business Unit** filters to show live dynamic filtering via FastAPI.
  4. **Unit Economics & Anomaly Alerts:** Show the Day-18 EC2 cost spike flagged automatically in the Isolation Forest Alerts table, and click **Export CSV** on the Service Breakdown table.

### Minute 3:15 – 3:45 | Wrap-Up
- *"Everything runs end-to-end with a single command (`python -m src.pipeline.run_all`), backed by automated dbt and Python tests. Thank you!"*
