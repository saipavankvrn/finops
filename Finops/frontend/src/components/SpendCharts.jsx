import PlotlyChart from "./PlotlyChart.jsx";

export default function SpendCharts({ dailySpend, waterfall }) {
  // Aggregate daily spend by date & provider
  const byProvider = {};
  dailySpend.forEach((row) => {
    const prov = row.provider_name;
    if (!byProvider[prov]) byProvider[prov] = {};
    byProvider[prov][row.charge_date] =
      (byProvider[prov][row.charge_date] || 0) + row.effective_cost;
  });

  const providerColors = {
    AWS: "#38bdf8",
    Azure: "#a78bfa",
  };

  const dailyTraces = Object.entries(byProvider).map(([provider, dateMap]) => {
    const dates = Object.keys(dateMap).sort();
    return {
      type: "bar",
      name: provider,
      x: dates,
      y: dates.map((d) => Number(dateMap[d].toFixed(2))),
      marker: { color: providerColors[provider] || "#34d399" },
    };
  });

  const waterfallTrace = [
    {
      type: "waterfall",
      orientation: "v",
      measure: waterfall.map((step) =>
        step.kind === "total" ? "total" : "relative"
      ),
      x: waterfall.map((step) => step.label),
      y: waterfall.map((step) => step.value),
      connector: { line: { color: "#475569" } },
      increasing: { marker: { color: "#38bdf8" } },
      decreasing: { marker: { color: "#34d399" } },
      totals: { marker: { color: "#fbbf24" } },
    },
  ];

  return (
    <section className="charts-grid">
      <div className="panel">
        <h2>Daily Multi-Cloud Spend Trend</h2>
        <p className="panel-sub">
          Normalized FOCUS 1.0 EffectiveCost across AWS and Azure
        </p>
        <PlotlyChart
          data={dailyTraces}
          layout={{
            barmode: "stack",
            xaxis: { gridcolor: "#1e293b" },
            yaxis: { title: "USD ($)", gridcolor: "#1e293b" },
            legend: { orientation: "h", y: 1.12 },
          }}
        />
      </div>

      <div className="panel">
        <h2>Cloud Spend Waterfall Bridge</h2>
        <p className="panel-sub">
          Gross Billed Cost minus Commitment Discounts to Net Effective Spend
        </p>
        <PlotlyChart
          data={waterfallTrace}
          layout={{
            xaxis: { gridcolor: "#1e293b" },
            yaxis: { title: "USD ($)", gridcolor: "#1e293b" },
          }}
        />
      </div>
    </section>
  );
}
