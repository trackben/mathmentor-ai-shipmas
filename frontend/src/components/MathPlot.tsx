import React, { useMemo, useState } from 'react';
import type { RiemannRect } from '../plot-eval.js';

export interface PlotPoint {
  x: number;
  y: number | null;
}

export interface PlotSeries {
  label: string;
  color: string;
  points: PlotPoint[];
  dashed?: boolean;
}

export interface PlotMarker {
  x: number;
  y: number;
  label?: string;
  color?: string;
}

export interface PlotVector {
  x0?: number;
  y0?: number;
  x1: number;
  y1: number;
  label?: string;
  color: string;
  dashed?: boolean;
}

export interface PlotPolygon {
  points: Array<[number, number]>;
  fill: string;
  stroke: string;
}

interface MathPlotProps {
  title: string;
  series?: PlotSeries[];
  xMin?: number;
  xMax?: number;
  yMin?: number;
  yMax?: number;
  rects?: RiemannRect[];
  markers?: PlotMarker[];
  vectors?: PlotVector[];
  polygons?: PlotPolygon[];
  interactive?: boolean;
}

export function MathPlot({
  title,
  series = [],
  xMin: propXMin,
  xMax: propXMax,
  yMin: propYMin,
  yMax: propYMax,
  rects = [],
  markers = [],
  vectors = [],
  polygons = [],
  interactive = true,
}: MathPlotProps) {
  const [hidden, setHidden] = useState<Record<string, boolean>>({});
  const [zoom, setZoom] = useState(1);
  const [panX, setPanX] = useState(0);
  const [panY, setPanY] = useState(0);
  const [hoverCoord, setHoverCoord] = useState<{ x: number; y: number } | null>(null);
  const [dragStart, setDragStart] = useState<{ x: number; y: number; px: number; py: number } | null>(
    null
  );

  const visibleSeries = useMemo(
    () => series.filter((s) => !hidden[s.label]),
    [series, hidden]
  );

  const bounds = useMemo(() => {
    const allPts = visibleSeries.flatMap((s) =>
      s.points.filter((p): p is { x: number; y: number } => p.y !== null && Number.isFinite(p.y))
    );
    const vecPts = vectors.flatMap((v) => [
      { x: v.x0 ?? 0, y: v.y0 ?? 0 },
      { x: v.x1, y: v.y1 },
    ]);
    const polyPts = polygons.flatMap((p) => p.points.map(([x, y]) => ({ x, y })));
    const combined = [...allPts, ...markers, ...vecPts, ...polyPts];

    let baseXMin = propXMin ?? (combined.length ? Math.min(...combined.map((p) => p.x)) : -4);
    let baseXMax = propXMax ?? (combined.length ? Math.max(...combined.map((p) => p.x)) : 4);
    if (Math.abs(baseXMax - baseXMin) < 1e-6) {
      baseXMin -= 1;
      baseXMax += 1;
    }

    let baseYMin = propYMin ?? (combined.length ? Math.min(...combined.map((p) => p.y)) : -4);
    let baseYMax = propYMax ?? (combined.length ? Math.max(...combined.map((p) => p.y)) : 4);
    if (propYMin === undefined || propYMax === undefined) {
      if (Math.abs(baseYMax - baseYMin) < 1e-6) {
        baseYMin -= 1;
        baseYMax += 1;
      } else {
        const pad = (baseYMax - baseYMin) * 0.14;
        if (propYMin === undefined) baseYMin -= pad;
        if (propYMax === undefined) baseYMax += pad;
      }
    }

    const cx = (baseXMin + baseXMax) / 2 + panX;
    const cy = (baseYMin + baseYMax) / 2 + panY;
    const halfW = (baseXMax - baseXMin) / (2 * zoom);
    const halfH = (baseYMax - baseYMin) / (2 * zoom);
    return {
      xMin: cx - halfW,
      xMax: cx + halfW,
      yMin: cy - halfH,
      yMax: cy + halfH,
    };
  }, [visibleSeries, markers, vectors, polygons, propXMin, propXMax, propYMin, propYMax, zoom, panX, panY]);

  const W = 620;
  const H = 260;
  const PAD = 34;
  const { xMin, xMax, yMin, yMax } = bounds;
  const mapX = (x: number) => PAD + ((x - xMin) / (xMax - xMin || 1)) * (W - 2 * PAD);
  const mapY = (y: number) => H - PAD - ((y - yMin) / (yMax - yMin || 1)) * (H - 2 * PAD);

  const zeroX = xMin <= 0 && xMax >= 0 ? mapX(0) : null;
  const zeroY = yMin <= 0 && yMax >= 0 ? mapY(0) : null;
  const jumpThreshold = Math.max(2, (yMax - yMin) * 0.65);

  function buildPaths(pts: PlotPoint[]): string[] {
    const paths: string[] = [];
    let current = '';
    let prevY: number | null = null;
    for (const p of pts) {
      if (p.y === null || !Number.isFinite(p.y) || p.y < yMin - 40 || p.y > yMax + 40) {
        if (current) {
          paths.push(current);
          current = '';
        }
        prevY = null;
        continue;
      }
      if (prevY !== null && Math.abs(p.y - prevY) > jumpThreshold) {
        if (current) {
          paths.push(current);
          current = '';
        }
      }
      const cmd = current ? 'L' : 'M';
      current += `${cmd}${mapX(p.x).toFixed(1)},${mapY(p.y).toFixed(1)} `;
      prevY = p.y;
    }
    if (current) paths.push(current);
    return paths;
  }

  const xTicks = Array.from({ length: 5 }, (_, i) => xMin + ((xMax - xMin) * i) / 4);
  const yTicks = Array.from({ length: 5 }, (_, i) => yMin + ((yMax - yMin) * i) / 4);

  function handlePointerMove(e: React.PointerEvent<SVGSVGElement>) {
    const rect = e.currentTarget.getBoundingClientRect();
    const svgX = ((e.clientX - rect.left) / rect.width) * W;
    const svgY = ((e.clientY - rect.top) / rect.height) * H;
    const mathX = xMin + ((svgX - PAD) / (W - 2 * PAD)) * (xMax - xMin);
    const mathY = yMax - ((svgY - PAD) / (H - 2 * PAD)) * (yMax - yMin);
    setHoverCoord({ x: mathX, y: mathY });

    if (dragStart) {
      const dx = ((e.clientX - dragStart.x) / rect.width) * (xMax - xMin);
      const dy = ((e.clientY - dragStart.y) / rect.height) * (yMax - yMin);
      setPanX(dragStart.px - dx);
      setPanY(dragStart.py + dy);
    }
  }

  const stepPanX = (xMax - xMin) * 0.15;
  const stepPanY = (yMax - yMin) * 0.15;

  return (
    <div className="plot-card" dir="ltr">
      <div className="plot-header">
        <span className="plot-title">{title}</span>
        <div className="plot-legend">
          {series.map((s) => (
            <button
              key={s.label}
              type="button"
              className={`legend-btn ${hidden[s.label] ? 'off' : ''}`}
              onClick={() => setHidden((prev) => ({ ...prev, [s.label]: !prev[s.label] }))}
            >
              <i style={{ background: s.color }} />
              {s.label}
            </button>
          ))}
        </div>
      </div>

      {interactive && (
        <div className="plot-controls">
          <button type="button" onClick={() => setZoom((z) => Math.min(8, z * 1.3))} aria-label="Zoom in">
            +
          </button>
          <button type="button" onClick={() => setZoom((z) => Math.max(0.25, z / 1.3))} aria-label="Zoom out">
            −
          </button>
          <button type="button" onClick={() => setPanX((p) => p - stepPanX)} aria-label="Pan left">
            ←
          </button>
          <button type="button" onClick={() => setPanX((p) => p + stepPanX)} aria-label="Pan right">
            →
          </button>
          <button type="button" onClick={() => setPanY((p) => p + stepPanY)} aria-label="Pan up">
            ↑
          </button>
          <button type="button" onClick={() => setPanY((p) => p - stepPanY)} aria-label="Pan down">
            ↓
          </button>
          <button
            type="button"
            onClick={() => {
              setZoom(1);
              setPanX(0);
              setPanY(0);
            }}
          >
            Reset
          </button>
          {hoverCoord && (
            <span className="plot-coords">
              ({hoverCoord.x.toFixed(2)}, {hoverCoord.y.toFixed(2)})
            </span>
          )}
        </div>
      )}

      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="plot-svg"
        role="img"
        aria-label={title}
        onPointerDown={(e) => setDragStart({ x: e.clientX, y: e.clientY, px: panX, py: panY })}
        onPointerUp={() => setDragStart(null)}
        onPointerLeave={() => {
          setDragStart(null);
          setHoverCoord(null);
        }}
        onPointerMove={handlePointerMove}
      >
        <defs>
          <clipPath id="plot-clip">
            <rect x={PAD} y={PAD} width={W - 2 * PAD} height={H - 2 * PAD} />
          </clipPath>
        </defs>

        {xTicks.map((tx, idx) => (
          <g key={`xt-${idx}`}>
            <line x1={mapX(tx)} y1={PAD} x2={mapX(tx)} y2={H - PAD} stroke="#eef2f7" strokeWidth="1" />
            <text x={mapX(tx)} y={H - 12} textAnchor="middle" fontSize="9" fill="#64748b">
              {tx.toFixed(1)}
            </text>
          </g>
        ))}

        {yTicks.map((ty, idx) => (
          <g key={`yt-${idx}`}>
            <line x1={PAD} y1={mapY(ty)} x2={W - PAD} y2={mapY(ty)} stroke="#eef2f7" strokeWidth="1" />
            <text x={PAD - 4} y={mapY(ty) + 3} textAnchor="end" fontSize="9" fill="#64748b">
              {ty.toFixed(1)}
            </text>
          </g>
        ))}

        {zeroX !== null && (
          <line x1={zeroX} y1={PAD} x2={zeroX} y2={H - PAD} stroke="#94a3b8" strokeWidth="1.2" />
        )}
        {zeroY !== null && (
          <line x1={PAD} y1={zeroY} x2={W - PAD} y2={zeroY} stroke="#94a3b8" strokeWidth="1.2" />
        )}

        <g clipPath="url(#plot-clip)">
          {polygons.map((poly, idx) => (
            <polygon
              key={`poly-${idx}`}
              points={poly.points.map(([x, y]) => `${mapX(x).toFixed(1)},${mapY(y).toFixed(1)}`).join(' ')}
              fill={poly.fill}
              stroke={poly.stroke}
              strokeWidth="1.5"
            />
          ))}

          {rects.map((r, idx) => {
            const xLeft = mapX(Math.min(r.x0, r.x1));
            const width = Math.max(1, Math.abs(mapX(r.x1) - mapX(r.x0)));
            const yTop = mapY(Math.max(0, r.height));
            const yBot = mapY(Math.min(0, r.height));
            return (
              <rect
                key={`rect-${idx}`}
                x={xLeft}
                y={yTop}
                width={width}
                height={Math.max(1, Math.abs(yBot - yTop))}
                fill={r.height >= 0 ? 'rgba(56, 90, 203, 0.22)' : 'rgba(220, 38, 38, 0.20)'}
                stroke={r.height >= 0 ? '#385acb' : '#dc2626'}
                strokeWidth="1"
              />
            );
          })}

          {visibleSeries.map((s) =>
            buildPaths(s.points).map((d, idx) => (
              <path
                key={`${s.label}-${idx}`}
                d={d}
                fill="none"
                stroke={s.color}
                strokeWidth="2.2"
                strokeDasharray={s.dashed ? '6 4' : undefined}
              />
            ))
          )}

          {vectors.map((v, idx) => {
            const x0 = mapX(v.x0 ?? 0);
            const y0 = mapY(v.y0 ?? 0);
            const x1 = mapX(v.x1);
            const y1 = mapY(v.y1);
            return (
              <g key={`vec-${idx}`}>
                <line
                  x1={x0}
                  y1={y0}
                  x2={x1}
                  y2={y1}
                  stroke={v.color}
                  strokeWidth="2.4"
                  strokeDasharray={v.dashed ? '5 4' : undefined}
                />
                <circle cx={x1} cy={y1} r="3.5" fill={v.color} />
                {v.label && (
                  <text x={x1 + 5} y={y1 - 5} fontSize="10" fontWeight="700" fill={v.color}>
                    {v.label}
                  </text>
                )}
              </g>
            );
          })}

          {markers.map((m, idx) => (
            <g key={`mk-${idx}`}>
              <circle cx={mapX(m.x)} cy={mapY(m.y)} r="4.5" fill={m.color ?? '#dc2626'} stroke="#fff" strokeWidth="1.2" />
              {m.label && (
                <text x={mapX(m.x) + 6} y={mapY(m.y) - 6} fontSize="10" fontWeight="700" fill={m.color ?? '#1e293b'}>
                  {m.label}
                </text>
              )}
            </g>
          ))}
        </g>
      </svg>

      <div className="plot-bounds">
        <span>
          x ∈ [{xMin.toFixed(2)}, {xMax.toFixed(2)}]
        </span>
        <span>
          y ∈ [{yMin.toFixed(2)}, {yMax.toFixed(2)}]
        </span>
      </div>
    </div>
  );
}
