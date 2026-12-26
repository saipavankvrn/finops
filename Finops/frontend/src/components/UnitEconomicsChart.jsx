import PlotlyChart from "./PlotlyChart.jsx";

export default function UnitEconomicsChart({ unitEconomics }) {
  const rows = unitEconomics || [];
  const dates = rows.map((r) => r.charge_date);

  const traces = [
    {
      type: "scatter",
      mode: "lines+markers",
      name: "Cost / Active User ($)",
      x: dates,
      y: rows.map((r) => r.cost_per_active_user),
      line: { color: "#38bdf8", width: 2.5 },
      marker: { size: 5 },
    },
    {
      type: "scatter",
      mode: "lines+markers",
      name: "Cost / Premium User ($)",
      x: dates,
      y: rows.map((r) => r.cost_per_premium_user),
      line: { color: "#fbbf24", width: 2.5 },
      marker: { size: 5 },
      yaxis: "y2",
    },
  ];

  return (
    <div className="panel">
      <h2>Unit Economics Trend (Cost per User)</h2>
      <p className="panel-sub">
        Daily cloud infrastructure cost allocated across Active Users and API-weighted Premium Users
      </p>
      <PlotlyChart
        data={traces}
        layout={{
          xaxis: { gridcolor: "#1e293b" },
          yaxis: { title: "Cost / DAU ($)", gridcolor: "#1e293b" },
          yaxis2: {
            title: "Cost / Premium ($)",
            overlaying: "y",
            side: "right",
            showgrid: false,
          },
          legend: { orientation: "h", y: 1.14 },
          margin: { t: 28, r: 58, b: 45, l: 55 },
        }}
      />
    </div>
  );
}
