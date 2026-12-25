import { useEffect, useRef } from "react";
import Plotly from "plotly.js-dist-min";

export default function PlotlyChart({ data, layout, style }) {
  const containerRef = useRef(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const mergedLayout = {
      paper_bgcolor: "rgba(0,0,0,0)",
      plot_bgcolor: "rgba(0,0,0,0)",
      font: { color: "#e2e8f0", family: "Inter, Segoe UI, sans-serif", size: 12 },
      margin: { t: 24, r: 20, b: 45, l: 55 },
      ...layout,
    };

    Plotly.react(el, data, mergedLayout, { responsive: true, displayModeBar: false });

    const observer = new ResizeObserver(() => {
      Plotly.Plots.resize(el);
    });
    observer.observe(el);

    return () => {
      observer.disconnect();
    };
  }, [data, layout]);

  return <div ref={containerRef} style={{ width: "100%", height: "360px", ...style }} />;
}
