function formatMoney(value) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value || 0);
}

function downloadCsv(rows, filename) {
  if (!rows.length) return;
  const headers = Object.keys(rows[0]);
  const csv = [
    headers.join(","),
    ...rows.map((r) => headers.map((h) => JSON.stringify(r[h] ?? "")).join(",")),
  ].join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

export default function ServiceBreakdownTable({ services }) {
  const rows = services || [];

  return (
    <section className="panel full-width">
      <div className="panel-header-row">
        <div>
          <h2>Cloud Service Category Breakdown</h2>
          <p className="panel-sub">
            FOCUS 1.0 spend distribution, savings, and share across AWS &amp; Azure
          </p>
        </div>
        <button
          type="button"
          className="export-btn"
          onClick={() => downloadCsv(rows, "finopsflow_service_breakdown.csv")}
          disabled={!rows.length}
        >
          Export CSV
        </button>
      </div>

      <div className="table-wrap">
        <table className="data-table">
          <thead>
            <tr>
              <th>Cloud</th>
              <th>Service Category</th>
              <th>Line Items</th>
              <th>Billed Cost</th>
              <th>Effective Cost</th>
              <th>Savings</th>
              <th>Share</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, idx) => (
              <tr key={`${row.provider_name}-${row.service_category}-${idx}`}>
                <td>{row.provider_name}</td>
                <td>{row.service_category}</td>
                <td>{Number(row.line_items).toLocaleString()}</td>
                <td>{formatMoney(row.billed_cost)}</td>
                <td>{formatMoney(row.effective_cost)}</td>
                <td className="savings-val">{formatMoney(row.discount_savings)}</td>
                <td>{Number(row.share_pct).toFixed(2)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
