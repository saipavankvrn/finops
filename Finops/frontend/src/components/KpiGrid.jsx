function formatCurrency(value, decimals = 0) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value || 0);
}

export default function KpiGrid({ kpis }) {
  if (!kpis) return null;

  const cards = [
    {
      label: "Total Effective Spend",
      value: formatCurrency(kpis.total_effective_cost),
      sub: `${kpis.billing_days} billing days (FOCUS 1.0)`,
      tone: "accent",
    },
    {
      label: "Gross Billed Cost",
      value: formatCurrency(kpis.total_billed_cost),
      sub: "Pre-discount invoiced spend",
      tone: "",
    },
    {
      label: "Commitment Savings",
      value: formatCurrency(kpis.total_discount_savings),
      sub: "SP / RI blended savings",
      tone: "green",
    },
    {
      label: "Avg Cost / Active User",
      value: formatCurrency(kpis.avg_cost_per_active_user, 4),
      sub: "Daily blended cloud cost per DAU",
      tone: "accent",
    },
    {
      label: "Avg Cost / Premium User",
      value: formatCurrency(kpis.avg_cost_per_premium_user, 4),
      sub: "API-weighted unit economics",
      tone: "amber",
    },
    {
      label: "Cost Spike Anomalies",
      value: String(kpis.anomaly_count ?? 0),
      sub: "Isolation Forest alerts",
      tone: kpis.anomaly_count > 0 ? "red" : "green",
    },
  ];

  return (
    <section className="kpi-grid">
      {cards.map((card) => (
        <div className="kpi-card" key={card.label}>
          <div className="kpi-label">{card.label}</div>
          <div className={`kpi-value ${card.tone}`}>{card.value}</div>
          <div className="kpi-sub">{card.sub}</div>
        </div>
      ))}
    </section>
  );
}
