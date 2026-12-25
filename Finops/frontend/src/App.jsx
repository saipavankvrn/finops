import { useEffect, useState } from "react";
import { getDailySpend, getKpis, getWaterfallBreakdown } from "./api/client.js";
import KpiGrid from "./components/KpiGrid.jsx";
import SpendCharts from "./components/SpendCharts.jsx";

export default function App() {
  const [provider, setProvider] = useState("ALL");
  const [businessUnit, setBusinessUnit] = useState("ALL");
  const [kpis, setKpis] = useState(null);
  const [dailySpend, setDailySpend] = useState([]);
  const [waterfall, setWaterfall] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const filters = { provider, business_unit: businessUnit };
        const [kpiRes, dailyRes, waterfallRes] = await Promise.all([
          getKpis(filters),
          getDailySpend(filters),
          getWaterfallBreakdown(),
        ]);
        if (!cancelled) {
          setKpis(kpiRes);
          setDailySpend(dailyRes);
          setWaterfall(waterfallRes);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err.message || "Failed to load FinOpsFlow data.");
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [provider, businessUnit]);

  const providers = kpis?.filters?.providers || ["AWS", "Azure"];
  const businessUnits = kpis?.filters?.business_units || [
    "Platform",
    "Data-AI",
    "Customer-App",
    "Shared-Services",
  ];

  return (
    <div className="app-shell">
      <header className="header">
        <div className="brand">
          <h1>FinOpsFlow Executive Dashboard</h1>
          <p>FOCUS 1.0 Cloud Cost Intelligence &amp; Unit Economics Engine</p>
        </div>

        <div className="filters">
          <div className="filter-group">
            <label htmlFor="provider-select">Cloud Provider</label>
            <select
              id="provider-select"
              value={provider}
              onChange={(e) => setProvider(e.target.value)}
            >
              <option value="ALL">All Clouds</option>
              {providers.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
          </div>

          <div className="filter-group">
            <label htmlFor="bu-select">Business Unit</label>
            <select
              id="bu-select"
              value={businessUnit}
              onChange={(e) => setBusinessUnit(e.target.value)}
            >
              <option value="ALL">All Business Units</option>
              {businessUnits.map((bu) => (
                <option key={bu} value={bu}>
                  {bu}
                </option>
              ))}
            </select>
          </div>
        </div>
      </header>

      {error && (
        <div className="error-banner">
          <strong>Backend Connection Issue:</strong> {error}. Make sure the FastAPI
          server is running on port 8000 (`uvicorn src.api.app:app --port 8000`).
        </div>
      )}

      {loading && !kpis ? (
        <div className="loading-state">Loading FinOpsFlow warehouse metrics...</div>
      ) : (
        <>
          <KpiGrid kpis={kpis} />
          <SpendCharts dailySpend={dailySpend} waterfall={waterfall} />
        </>
      )}
    </div>
  );
}
