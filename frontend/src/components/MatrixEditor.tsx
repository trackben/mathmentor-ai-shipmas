import React, { useRef } from 'react';
import katex from 'katex';

export type MatrixGrid = string[][];

export function resizeMatrixGrid(grid: MatrixGrid, rows: number, cols: number, fill = '0'): MatrixGrid {
  return Array.from({ length: rows }, (_, i) =>
    Array.from({ length: cols }, (_, j) => (grid[i]?.[j] !== undefined ? grid[i][j] : fill))
  );
}

export function scalarToLatex(raw: string): string {
  const s = raw.trim();
  const frac = s.match(/^(-?\d+)\s*\/\s*(\d+)$/);
  if (frac) {
    const sign = frac[1].startsWith('-') ? '-' : '';
    const num = frac[1].replace(/^-/, '');
    return `${sign}\\frac{${num}}{${frac[2]}}`;
  }
  return s
    .replaceAll('*', ' \\cdot ')
    .replace(/\bsqrt\b/g, '\\sqrt')
    .replace(/\bpi\b/g, '\\pi');
}

export function matrixToLatex(rows: (string | number)[][]): string {
  const body = rows.map((r) => r.map((v) => scalarToLatex(String(v))).join(' & ')).join(' \\\\ ');
  return `\\begin{bmatrix} ${body} \\end{bmatrix}`;
}

export function KatexMatrix({ rows }: { rows: (string | number)[][] }) {
  return (
    <span
      className="math"
      dir="ltr"
      dangerouslySetInnerHTML={{
        __html: katex.renderToString(matrixToLatex(rows), { throwOnError: false, trust: false }),
      }}
    />
  );
}

interface MatrixEditorProps {
  label: string;
  grid: MatrixGrid;
  onChange: (next: MatrixGrid) => void;
  onResize?: (rows: number, cols: number) => void;
  allowResize?: boolean;
  rowsLabel?: string;
  colsLabel?: string;
  pasteHint?: string;
}

export function MatrixEditor({
  label,
  grid,
  onChange,
  onResize,
  allowResize = false,
  rowsLabel = 'Rows',
  colsLabel = 'Cols',
  pasteHint,
}: MatrixEditorProps) {
  const rows = grid.length;
  const cols = grid[0]?.length ?? 1;
  const refs = useRef<Record<string, HTMLInputElement | null>>({});

  function handleKeyDown(e: React.KeyboardEvent<HTMLInputElement>, r: number, c: number) {
    let nr = r;
    let nc = c;
    if (e.key === 'ArrowUp') nr = Math.max(0, r - 1);
    else if (e.key === 'ArrowDown') nr = Math.min(rows - 1, r + 1);
    else if (e.key === 'ArrowLeft' && e.currentTarget.selectionStart === 0) nc = Math.max(0, c - 1);
    else if (
      e.key === 'ArrowRight' &&
      e.currentTarget.selectionStart === e.currentTarget.value.length
    )
      nc = Math.min(cols - 1, c + 1);
    else return;

    if (nr !== r || nc !== c) {
      e.preventDefault();
      refs.current[`${nr}-${nc}`]?.focus();
    }
  }

  function handlePaste(e: React.ClipboardEvent<HTMLInputElement>, startR: number, startC: number) {
    const raw = e.clipboardData.getData('text').trim();
    if (!raw.includes('\n') && !raw.includes('\t') && !raw.includes(';') && !raw.startsWith('[[')) {
      return;
    }
    e.preventDefault();
    let parsed: string[][] = [];
    if (raw.startsWith('[[') && raw.endsWith(']]')) {
      const inner = raw.slice(2, -2);
      parsed = inner.split(/\]\s*,\s*\[/).map((row) => row.split(',').map((v) => v.trim()));
    } else {
      parsed = raw
        .split(/\r?\n|;/)
        .map((line) => line.trim())
        .filter(Boolean)
        .map((line) => line.split(/\t|,|\s+/).map((v) => v.trim()).filter(Boolean));
    }
    if (!parsed.length) return;
    const neededR = Math.min(8, Math.max(rows, startR + parsed.length));
    const neededC = Math.min(8, Math.max(cols, startC + Math.max(...parsed.map((r) => r.length))));
    const next = resizeMatrixGrid(grid, neededR, neededC);
    parsed.forEach((pRow, ri) => {
      pRow.forEach((val, ci) => {
        if (startR + ri < 8 && startC + ci < 8) {
          next[startR + ri][startC + ci] = val;
        }
      });
    });
    if (onResize && (neededR !== rows || neededC !== cols)) {
      onResize(neededR, neededC);
    }
    onChange(next);
  }

  return (
    <div className="matrix-block">
      <div className="matrix-header">
        <span className="matrix-label">{label}</span>
        {allowResize && onResize && (
          <div className="matrix-dims" dir="ltr">
            <label>
              {rowsLabel}
              <input
                type="number"
                min={1}
                max={8}
                value={rows}
                onChange={(e) => onResize(Math.min(8, Math.max(1, Number(e.target.value) || 1)), cols)}
              />
            </label>
            <label>
              {colsLabel}
              <input
                type="number"
                min={1}
                max={8}
                value={cols}
                onChange={(e) => onResize(rows, Math.min(8, Math.max(1, Number(e.target.value) || 1)))}
              />
            </label>
          </div>
        )}
      </div>
      <div className="matrix-scroll" dir="ltr">
        <div
          className="matrix-grid"
          style={{ gridTemplateColumns: `repeat(${cols}, minmax(60px, 82px))` }}
        >
          {grid.map((row, i) =>
            row.map((val, j) => (
              <input
                key={`${i}-${j}`}
                ref={(el) => {
                  refs.current[`${i}-${j}`] = el;
                }}
                type="text"
                dir="ltr"
                aria-label={`${label} (${i + 1},${j + 1})`}
                value={val}
                onKeyDown={(e) => handleKeyDown(e, i, j)}
                onPaste={(e) => handlePaste(e, i, j)}
                onChange={(e) => {
                  const v = e.target.value;
                  onChange(
                    grid.map((r, ri) => (ri === i ? r.map((c, ci) => (ci === j ? v : c)) : r))
                  );
                }}
              />
            ))
          )}
        </div>
      </div>
      <div className="matrix-katex-preview" dir="ltr">
        <KatexMatrix rows={grid} />
        {pasteHint && <small className="paste-hint">{pasteHint}</small>}
      </div>
    </div>
  );
}
