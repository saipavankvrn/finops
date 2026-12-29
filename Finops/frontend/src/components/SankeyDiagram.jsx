import PlotlyChart from "./PlotlyChart.jsx";

function nodeColor(name) {
  if (name === "Total Cloud Spend") return "#38bdf8";
  if (name.startsWith("Cloud: AWS")) return "#0ea5e9";
  if (name.startsWith("Cloud: Azure")) return "#a78bfa";
  if (name.startsWith("BU: ")) return "#6366f1";
  if (name.startsWith("Svc: ")) return "#34d399";
  return "#fbbf24";
}

export default function SankeyDiagram({ sankey }) {
  const nodes = sankey?.nodes || [];
  const links = (sankey?.links || []).filter((l) => Number(l.value) > 0);

  if (!nodes.length || !links.length) {
    return (
      <section className="panel full-width">
        <h2>End-to-End Cloud Spend Allocation Sankey</h2>
        <p className="panel-sub">No spend flow data available for the selected filters.</p>
      </section>
    );
  }

  const indexByName = new Map(nodes.map((n, idx) => [n.name, idx]));

  const trace = [
    {
      type: "sankey",
      orientation: "h",
      arrangement: "snap",
      node: {
        pad: 18,
        thickness: 20,
        line: { color: "#0f172a", width: 1 },
        label: nodes.map((n) => n.name),
        color: nodes.map((n) => nodeColor(n.name)),
      },
      link: {
        source: links.map((l) => indexByName.get(l.source)),
        target: links.map((l) => indexByName.get(l.target)),
        value: links.map((l) => l.value),
        color: "rgba(148, 163, 184, 0.25)",
        hovertemplate: "%{source.label} → %{target.label}<br>Spend: $%{value:,.2f}<extra></extra>",
      },
    },
  ];

  return (
    <section className="panel full-width">
      <h2>End-to-End Cloud Spend Allocation Sankey</h2>
      <p className="panel-sub">
        Traces Total Cloud Spend through Cloud Providers, Business Units, and Service Categories down to Cost per Unit pools
      </p>
      <PlotlyChart
        data={trace}
        style={{ height: "450px" }}
        layout={{
          margin: { t: 16, r: 170, b: 20, l: 20 },
        }}
      />
    </section>
  );
}
