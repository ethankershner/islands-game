/** Small pixel-ink charts shared by the observer and the blockade view. */

/** A stepped line chart over the Tides watched, in ink on parchment. */
export function LineChart<P extends { tide: number }>({
  history,
  series,
  height = 110,
  note,
  empty = "Run the simulation to draw this chart.",
  max: fixedMax,
}: {
  history: P[];
  series: { name: string; color: string; get: (p: P) => number }[];
  height?: number;
  note?: string;
  empty?: string;
  max?: number;
}) {
  const W = 360;
  const H = height;
  const pad = 4;
  if (history.length < 2) return <p className="muted chart-empty">{empty}</p>;
  const t0 = history[0].tide;
  const t1 = history[history.length - 1].tide;
  const max = fixedMax ?? Math.max(1, ...series.flatMap((s) => history.map(s.get)));
  const x = (t: number) => pad + ((W - 2 * pad) * (t - t0)) / Math.max(1, t1 - t0);
  const y = (v: number) => H - pad - ((H - 2 * pad) * v) / max;
  const path = (get: (p: P) => number) =>
    history
      .map((p, i) => {
        const px = Math.round(x(p.tide));
        const py = Math.round(y(get(p)));
        return i === 0 ? `M${px},${py}` : `H${px}V${py}`;
      })
      .join("");
  return (
    <figure className="linechart">
      <svg
        viewBox={`0 0 ${W} ${H}`}
        preserveAspectRatio="none"
        shapeRendering="crispEdges"
        role="img"
        aria-label={series.map((s) => s.name).join(", ")}
      >
        <rect x="0" y="0" width={W} height={H} className="lc-bg" />
        {[0.25, 0.5, 0.75].map((f) => (
          <line
            key={f}
            x1={0}
            x2={W}
            y1={Math.round(pad + (H - 2 * pad) * f)}
            y2={Math.round(pad + (H - 2 * pad) * f)}
            className="lc-grid"
          />
        ))}
        {series.map((s) => (
          <path key={s.name} d={path(s.get)} fill="none" stroke={s.color} strokeWidth={2} />
        ))}
      </svg>
      <figcaption>
        <span>T{t0}</span>
        <span className="muted">
          max {max}
          {note ? ` · ${note}` : ""}
        </span>
        <span>T{t1}</span>
      </figcaption>
    </figure>
  );
}

/** A tiny trend line for a table cell. */
export function Spark({ values }: { values: (number | null)[] }) {
  const v = values.filter((x): x is number => x !== null);
  if (v.length < 2) return <span className="muted">–</span>;
  const lo = Math.min(...v);
  const hi = Math.max(...v);
  const W = 60;
  const H = 14;
  const pts = v.map(
    (n, i) =>
      `${Math.round((W * i) / (v.length - 1))},${Math.round(H - 1 - ((H - 2) * (n - lo)) / Math.max(0.01, hi - lo))}`,
  );
  const up = v[v.length - 1] >= v[0];
  return (
    <svg
      width={W}
      height={H}
      viewBox={`0 0 ${W} ${H}`}
      shapeRendering="crispEdges"
      aria-label={up ? "rising" : "falling"}
    >
      <polyline points={pts.join(" ")} fill="none" stroke={up ? "#3a2410" : "#8a2418"} strokeWidth={1.5} />
    </svg>
  );
}
