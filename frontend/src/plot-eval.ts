/** Safe recursive-descent numeric evaluator for plotting f(x) without eval(). */

const FUNCS: Record<string, (v: number) => number> = {
  exp: Math.exp,
  sin: Math.sin,
  cos: Math.cos,
  tan: Math.tan,
  log: (v) => (v > 0 ? Math.log(v) : Number.NaN),
  sqrt: (v) => (v >= 0 ? Math.sqrt(v) : Number.NaN),
  abs: Math.abs,
};

export function evalExpressionAt(expr: string, xVal: number): number | null {
  const clean = expr.replaceAll('**', '^').replace(/\s+/g, '');
  if (!clean || clean.length > 240) return null;

  let pos = 0;

  function parseExpr(): number {
    let left = parseTerm();
    while (pos < clean.length && (clean[pos] === '+' || clean[pos] === '-')) {
      const op = clean[pos++];
      const right = parseTerm();
      left = op === '+' ? left + right : left - right;
    }
    return left;
  }

  function parseTerm(): number {
    let left = parsePower();
    while (pos < clean.length && (clean[pos] === '*' || clean[pos] === '/')) {
      const op = clean[pos++];
      const right = parsePower();
      left = op === '*' ? left * right : left / right;
    }
    return left;
  }

  function parsePower(): number {
    let base = parseUnary();
    if (pos < clean.length && clean[pos] === '^') {
      pos++;
      const exp = parsePower();
      base = Math.pow(base, exp);
    }
    return base;
  }

  function parseUnary(): number {
    if (clean[pos] === '+') {
      pos++;
      return parseUnary();
    }
    if (clean[pos] === '-') {
      pos++;
      return -parseUnary();
    }
    return parsePrimary();
  }

  function parsePrimary(): number {
    if (clean[pos] === '(') {
      pos++;
      const v = parseExpr();
      if (clean[pos] === ')') pos++;
      return v;
    }
    const numMatch = clean.slice(pos).match(/^(?:\d+\.?\d*|\.\d+)/);
    if (numMatch) {
      pos += numMatch[0].length;
      return Number(numMatch[0]);
    }
    const idMatch = clean.slice(pos).match(/^[A-Za-z_]+/);
    if (idMatch) {
      const name = idMatch[0].toLowerCase();
      pos += name.length;
      if (name === 'x') return xVal;
      if (name === 'pi') return Math.PI;
      if (name === 'e') return Math.E;
      if (name in FUNCS && clean[pos] === '(') {
        pos++;
        const arg = parseExpr();
        if (clean[pos] === ')') pos++;
        return FUNCS[name](arg);
      }
    }
    return Number.NaN;
  }

  try {
    const val = parseExpr();
    return pos === clean.length && Number.isFinite(val) && Math.abs(val) < 1e4 ? val : null;
  } catch {
    return null;
  }
}

export function sampleExpression(
  expr: string,
  xMin = -3.14,
  xMax = 3.14,
  count = 121
): Array<{ x: number; y: number | null }> {
  const n = Math.min(301, Math.max(11, count));
  const pts: Array<{ x: number; y: number | null }> = [];
  for (let i = 0; i < n; i++) {
    const xv = xMin + ((xMax - xMin) * i) / (n - 1);
    pts.push({ x: xv, y: evalExpressionAt(expr, xv) });
  }
  return pts;
}

export function wrapPeriodicToPi(xVal: number): number {
  const twoPi = 2 * Math.PI;
  let wrapped = ((xVal + Math.PI) % twoPi + twoPi) % twoPi - Math.PI;
  if (Math.abs(wrapped - -Math.PI) < 1e-9 && xVal > 0) wrapped = Math.PI;
  return wrapped;
}

export type RiemannRule = 'left' | 'right' | 'midpoint';

export interface RiemannRect {
  x0: number;
  x1: number;
  height: number;
}

export function computeRiemannRects(
  expr: string,
  a: number,
  b: number,
  n: number,
  rule: RiemannRule
): { rects: RiemannRect[]; signedSum: number; geometricSum: number } {
  const count = Math.min(80, Math.max(1, Math.round(n)));
  const dx = (b - a) / count;
  const rects: RiemannRect[] = [];
  let signedSum = 0;
  let geometricSum = 0;

  for (let i = 0; i < count; i++) {
    const x0 = a + i * dx;
    const x1 = x0 + dx;
    const sampleX = rule === 'left' ? x0 : rule === 'right' ? x1 : (x0 + x1) / 2;
    const y = evalExpressionAt(expr, sampleX) ?? 0;
    rects.push({ x0, x1, height: y });
    signedSum += y * dx;
    geometricSum += Math.abs(y * dx);
  }
  return { rects, signedSum, geometricSum };
}
