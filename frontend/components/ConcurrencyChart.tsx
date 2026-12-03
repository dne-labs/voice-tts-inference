"use client";

export type ConcurrencyPoint = {
  concurrency: number;
  ttfaP50: number;
  ttfaP90: number;
};

export function ConcurrencyChart({ points }: { points: ConcurrencyPoint[] }) {
  const max = Math.max(1, ...points.map((point) => point.ttfaP90));
  if (points.length === 0) {
    return <p>Run the sweep to compare first-audio latency at different concurrency levels.</p>;
  }

  return (
    <div className="chart" aria-label="TTFA at different concurrency levels">
      {points.map((point) => (
        <div className="chart-row" key={point.concurrency}>
          <span>{point.concurrency} users</span>
          <div className="chart-track">
            <div
              className="chart-fill"
              style={{ width: Math.max(2, (point.ttfaP90 / max) * 100) + "%" }}
            />
          </div>
          <span>p50 {point.ttfaP50.toFixed(0)} / p90 {point.ttfaP90.toFixed(0)} ms</span>
        </div>
      ))}
    </div>
  );
}
