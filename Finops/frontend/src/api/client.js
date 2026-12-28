const API_BASE = import.meta.env.VITE_API_BASE || "";

async function requestJson(path) {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body || res.statusText}`);
  }
  return res.json();
}

function buildQuery(params) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value && value !== "ALL") {
      search.set(key, value);
    }
  });
  const qs = search.toString();
  return qs ? `?${qs}` : "";
}

export function getKpis(filters = {}) {
  return requestJson(`/api/kpis${buildQuery(filters)}`);
}

export function getDailySpend(filters = {}) {
  return requestJson(`/api/spend/daily${buildQuery(filters)}`);
}

export function getWaterfallBreakdown(filters = {}) {
  return requestJson(`/api/spend/waterfall${buildQuery(filters)}`);
}

export function getServiceBreakdown(filters = {}) {
  return requestJson(`/api/spend/services${buildQuery(filters)}`);
}

export function getSankeyFlow(filters = {}) {
  return requestJson(`/api/spend/sankey${buildQuery(filters)}`);
}

export function getUnitEconomics() {
  return requestJson("/api/unit-economics");
}

export function getAnomalies() {
  return requestJson("/api/anomalies?only_flagged=true");
}
