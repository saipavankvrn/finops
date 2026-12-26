function formatMoney(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value || 0);
}

export default function AnomalyLedger({ anomalies }) {
  const rows = anomalies || [];

  return (
    <div className="panel">
      <h2>Isolation Forest Cost Anomaly Alerts</h2>
      <p className="panel-sub">
        Automated spend spike detections exceeding historical median baselines
      </p>

      {rows.length === 0 ? (
        <div className="empty-state">
          No anomalous cost spikes detected in the current billing window.
        </div>
      ) : (
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Cloud</th>
                <th>Service</th>
                <th>Observed</th>
                <th>Baseline</th>
                <th>Spike</th>
                <th>Severity</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((a, idx) => (
                <tr key={`${a.charge_date}-${a.provider_name}-${a.service_category}-${idx}`}>
                  <td>{a.charge_date}</td>
                  <td>{a.provider_name}</td>
                  <td>{a.service_category}</td>
                  <td>{formatMoney(a.observed_cost)}</td>
                  <td>{formatMoney(a.baseline_median_cost)}</td>
                  <td className="spike-val">+{Number(a.spike_pct).toFixed(1)}%</td>
                  <td>
                    <span className={`badge ${String(a.severity).toLowerCase()}`}>
                      {a.severity}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
