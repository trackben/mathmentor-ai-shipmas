import React, { useEffect, useMemo, useState } from 'react';
import { requestJson } from '../api-response.js';
import type { Language } from '../calculus-data.js';
import {
  computeRiemannRects,
  evalExpressionAt,
  RiemannRule,
  sampleExpression,
  wrapPeriodicToPi,
} from '../plot-eval.js';
import { MathPlot, PlotMarker, PlotSeries } from './MathPlot.js';

type LabMode = 'diff' | 'integral' | 'taylor' | 'fourier' | 'linalg_ode';

interface FourierCache {
  expression: string;
  a0: string;
  constant_term: string;
  an: string[];
  bn: string[];
  parity: string;
}

const V_COPY = {
  en: {
    tag: 'MATHEMATICAL LABORATORY · EXPLORATION MODE',
    title: 'Interactive Mathematical Visualizations',
    modeBadge: 'Exploration mode (separate from graded verification)',
    tabs: {
      diff: 'Differential calculus',
      integral: 'Integrals & Riemann',
      taylor: 'Limits & Taylor',
      fourier: 'Fourier (N=1–20)',
      linalg_ode: '2×2 Linear & ODE',
    },
    exprLabel: 'Function f(x)',
    x0Label: 'Point x₀',
    boundsA: 'Lower a',
    boundsB: 'Upper b',
    riemannN: 'Rectangles n',
    ruleLabel: 'Riemann rule',
    ruleLeft: 'Left',
    ruleRight: 'Right',
    ruleMid: 'Midpoint',
    degreeLabel: 'Taylor degree n (0–12)',
    harmonicsLabel: 'Harmonics N (1–20)',
    singleHarmonic: 'Highlight harmonic k (0 = off)',
    periodicExt: 'Periodic extension [-2π, 2π]',
    tangentEq: 'Tangent at x₀',
    exactIntegral: 'Exact symbolic integral',
    signedSum: 'Signed Riemann sum',
    geomArea: 'Geometric area Σ|f|Δx',
    absError: 'Absolute error |f(x₀) − Tₙ(x₀)|',
    taylorCaveat: 'Numeric plots illustrate local approximation only and do not prove series convergence.',
    detArea: 'Signed area (det A)',
    odeCand: 'Candidate curve y(x) (not a general ODE solver)',
    refresh: 'Update symbolic data',
    networkError: 'Service unavailable.',
    timeoutError: 'Computation timed out.',
    busyError: 'Service busy.',
    invalidError: 'Invalid expression.',
  },
  fr: {
    tag: 'LABORATOIRE MATHÉMATIQUE · MODE EXPLORATION',
    title: 'Visualisations Mathématiques Interactives',
    modeBadge: 'Mode Exploration (distinct du mode Vérification)',
    tabs: {
      diff: 'Calcul différentiel',
      integral: 'Intégrales & Riemann',
      taylor: 'Limites & Taylor',
      fourier: 'Fourier (N=1–20)',
      linalg_ode: 'Linéaire 2×2 & EDO',
    },
    exprLabel: 'Fonction f(x)',
    x0Label: 'Point x₀',
    boundsA: 'Borne a',
    boundsB: 'Borne b',
    riemannN: 'Rectangles n',
    ruleLabel: 'Méthode de Riemann',
    ruleLeft: 'Gauche',
    ruleRight: 'Droite',
    ruleMid: 'Point milieu',
    degreeLabel: 'Degré de Taylor n (0–12)',
    harmonicsLabel: 'Harmoniques N (1–20)',
    singleHarmonic: 'Harmonique individuelle k (0 = aucune)',
    periodicExt: 'Prolongement périodique [-2π, 2π]',
    tangentEq: 'Tangente en x₀',
    exactIntegral: 'Intégrale symbolique exacte',
    signedSum: 'Somme signée de Riemann',
    geomArea: 'Aire géométrique Σ|f|Δx',
    absError: 'Erreur absolue |f(x₀) − Tₙ(x₀)|',
    taylorCaveat: 'Une visualisation numérique illustre une approximation locale sans constituer une preuve de convergence.',
    detArea: 'Aire signée (dét A)',
    odeCand: 'Courbe candidate y(x) (pas un solveur général)',
    refresh: 'Actualiser les données symboliques',
    networkError: 'Service indisponible.',
    timeoutError: 'Calcul expiré.',
    busyError: 'Service occupé.',
    invalidError: 'Expression invalide.',
  },
  ar: {
    tag: 'المختبر الرياضي · وضع الاستكشاف',
    title: 'التمثيلات البيانية التفاعلية',
    modeBadge: 'وضع الاستكشاف (منفصل عن وضع التحقق)',
    tabs: {
      diff: 'التفاضل والمماس',
      integral: 'التكامل ومجاميع ريمان',
      taylor: 'النهايات وتايلور',
      fourier: 'فورييه (N=1–20)',
      linalg_ode: 'تحويل خطي 2×2 و EDO',
    },
    exprLabel: 'الدالة f(x)',
    x0Label: 'النقطة x₀',
    boundsA: 'الحد الأدنى a',
    boundsB: 'الحد الأعلى b',
    riemannN: 'عدد المستطيلات n',
    ruleLabel: 'قاعدة ريمان',
    ruleLeft: 'اليسار',
    ruleRight: 'اليمين',
    ruleMid: 'نقطة المنتصف',
    degreeLabel: 'درجة تايلور n (0–12)',
    harmonicsLabel: 'التوافقيات N (1–20)',
    singleHarmonic: 'إبراز التوافقية k (0 = إيقاف)',
    periodicExt: 'تمديد دوري [-2π, 2π]',
    tangentEq: 'المماس عند x₀',
    exactIntegral: 'التكامل الرمزي الدقيق',
    signedSum: 'مجموع ريمان الجبري',
    geomArea: 'المساحة الهندسية Σ|f|Δx',
    absError: 'الخطأ المطلق |f(x₀) − Tₙ(x₀)|',
    taylorCaveat: 'الرسم العددي يوضح التقريب محلياً فقط ولا يُعدّ برهاناً على التقارب.',
    detArea: 'المساحة الجبرية (det A)',
    odeCand: 'منحنى الحل المقترح y(x) (ليس حلالاً عاماً)',
    refresh: 'تحديث البيانات الرمزية',
    networkError: 'الخدمة غير متاحة.',
    timeoutError: 'انتهت مهلة الحساب.',
    busyError: 'الخدمة مشغولة.',
    invalidError: 'تعبير غير صالح.',
  },
} as const;

export function VisualizationsWorkspace({ language }: { language: Language }) {
  const t = V_COPY[language];
  const [labMode, setLabMode] = useState<LabMode>('diff');

  // Shared / Differential state
  const [expr, setExpr] = useState('x^2');
  const [x0, setX0] = useState(1);
  const [deriv1, setDeriv1] = useState('2*x');
  const [deriv2, setDeriv2] = useState('2');
  const [critPts, setCritPts] = useState<PlotMarker[]>([]);

  // Integral state
  const [boundA, setBoundA] = useState('0');
  const [boundB, setBoundB] = useState('1');
  const [riemannN, setRiemannN] = useState(10);
  const [riemannRule, setRiemannRule] = useState<RiemannRule>('midpoint');
  const [exactIntegral, setExactIntegral] = useState<string>('1/3');

  // Taylor state
  const [taylorDegree, setTaylorDegree] = useState(4);
  const [taylorPoly, setTaylorPoly] = useState('1 + x + x**2/2 + x**3/6 + x**4/24');

  // Fourier state (cached 20 harmonics so slider is instant!)
  const [fourierN, setFourierN] = useState(5);
  const [highlightK, setHighlightK] = useState(0);
  const [periodicExt, setPeriodicExt] = useState(false);
  const [fourierCache, setFourierCache] = useState<FourierCache | null>(null);

  // 2x2 Linear & ODE state
  const [mat2, setMat2] = useState<[number, number, number, number]>([2, 1, 0, 1.5]);
  const [odeCand, setOdeCand] = useState('exp(x)');
  const [odeIcX, setOdeIcX] = useState(0);
  const [odeIcY, setOdeIcY] = useState(1);

  const [error, setError] = useState('');

  async function syncSymbolic() {
    setError('');
    try {
      if (labMode === 'diff') {
        const [d1, d2, cp] = await Promise.all([
          requestJson('/api/calculus/higher-derivative', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ expression: expr, order: 1 }),
          }, t) as Promise<{ expression: string }>,
          requestJson('/api/calculus/higher-derivative', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ expression: expr, order: 2 }),
          }, t) as Promise<{ expression: string }>,
          requestJson('/api/calculus/critical-points', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ expression: expr }),
          }, t) as Promise<{ critical_points?: Array<{ x: string; value: string; classification: string }> }>,
        ]);
        setDeriv1(d1.expression);
        setDeriv2(d2.expression);
        const mks: PlotMarker[] = (cp.critical_points ?? [])
          .map((p): PlotMarker | null => {
            const px = evalExpressionAt(p.x, 0);
            const py = evalExpressionAt(p.value, 0);
            if (px === null || py === null) return null;
            return { x: px, y: py, label: p.classification === 'local_minimum' ? 'min' : p.classification === 'local_maximum' ? 'max' : 'crit', color: '#7c3aed' };
          })
          .filter((m): m is PlotMarker => m !== null);
        setCritPts(mks);
      } else if (labMode === 'integral') {
        const res = (await requestJson('/api/calculus/definite-integral', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ expression: expr, lower: boundA, upper: boundB }),
        }, t)) as { value: string };
        setExactIntegral(res.value);
      } else if (labMode === 'taylor') {
        const res = (await requestJson('/api/calculus/taylor', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ expression: expr, point: '0', degree: taylorDegree }),
        }, t)) as { polynomial: string };
        setTaylorPoly(res.polynomial);
      } else if (labMode === 'fourier') {
        const res = (await requestJson('/api/fourier/coefficients', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ expression: expr, terms: Math.min(20, Math.max(5, fourierN)) }),
        }, t)) as FourierCache;
        setFourierCache({ ...res, expression: expr });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : t.networkError);
    }
  }

  useEffect(() => {
    if (labMode === 'taylor' && taylorDegree !== 4) {
      void syncSymbolic();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [taylorDegree]);

  // Differential plot data
  const diffData = useMemo(() => {
    const fPts = sampleExpression(expr, -3.5, 3.5, 141);
    const d1Pts = sampleExpression(deriv1, -3.5, 3.5, 141);
    const d2Pts = sampleExpression(deriv2, -3.5, 3.5, 141);
    const fx0 = evalExpressionAt(expr, x0);
    const slope = evalExpressionAt(deriv1, x0);
    const series: PlotSeries[] = [
      { label: 'f(x)', color: '#385acb', points: fPts },
      { label: "f'(x)", color: '#16a34a', points: d1Pts, dashed: true },
      { label: "f''(x)", color: '#9333ea', points: d2Pts, dashed: true },
    ];
    const markers: PlotMarker[] = [...critPts];
    let tangentText = '—';
    if (fx0 !== null && slope !== null) {
      const intercept = fx0 - slope * x0;
      const tanPts = [-3.5, 3.5].map((xv) => ({ x: xv, y: slope * xv + intercept }));
      series.push({ label: 'Tangent', color: '#ea580c', points: tanPts });
      markers.push({ x: x0, y: fx0, label: `x₀=${x0.toFixed(1)}`, color: '#ea580c' });
      const sign = intercept >= 0 ? '+' : '-';
      tangentText = `y = ${slope.toFixed(2)}·x ${sign} ${Math.abs(intercept).toFixed(2)}`;
    }
    return { series, markers, tangentText };
  }, [expr, deriv1, deriv2, x0, critPts]);

  // Integral + Riemann data
  const integralData = useMemo(() => {
    const aNum = evalExpressionAt(boundA, 0) ?? 0;
    const bNum = evalExpressionAt(boundB, 0) ?? 1;
    const lo = Math.min(aNum, bNum);
    const hi = Math.max(aNum, bNum);
    const span = Math.max(2, (hi - lo) * 1.5);
    const fPts = sampleExpression(expr, lo - span * 0.25, hi + span * 0.25, 121);
    const riemann = computeRiemannRects(expr, aNum, bNum, riemannN, riemannRule);
    return { fPts, ...riemann };
  }, [expr, boundA, boundB, riemannN, riemannRule]);

  // Fourier cached series
  const fourierData = useMemo(() => {
    if (!fourierCache) return null;
    const xMin = periodicExt ? -2 * Math.PI : -Math.PI;
    const xMax = periodicExt ? 2 * Math.PI : Math.PI;
    const count = 161;
    const fPts: Array<{ x: number; y: number | null }> = [];
    const sPts: Array<{ x: number; y: number | null }> = [];
    const hPts: Array<{ x: number; y: number | null }> = [];

    const a0Half = evalExpressionAt(fourierCache.constant_term, 0) ?? 0;
    const anVals = fourierCache.an.slice(0, fourierN).map((v) => evalExpressionAt(v, 0) ?? 0);
    const bnVals = fourierCache.bn.slice(0, fourierN).map((v) => evalExpressionAt(v, 0) ?? 0);

    for (let i = 0; i < count; i++) {
      const xv = xMin + ((xMax - xMin) * i) / (count - 1);
      const wrapped = periodicExt ? wrapPeriodicToPi(xv) : xv;
      fPts.push({ x: xv, y: evalExpressionAt(fourierCache.expression, wrapped) });

      let sum = a0Half;
      for (let n = 1; n <= fourierN; n++) {
        sum += anVals[n - 1] * Math.cos(n * xv) + bnVals[n - 1] * Math.sin(n * xv);
      }
      sPts.push({ x: xv, y: sum });

      if (highlightK >= 1 && highlightK <= fourierN) {
        const hk =
          anVals[highlightK - 1] * Math.cos(highlightK * xv) +
          bnVals[highlightK - 1] * Math.sin(highlightK * xv);
        hPts.push({ x: xv, y: hk });
      }
    }
    const series: PlotSeries[] = [
      { label: 'f(x)', color: '#64748b', dashed: true, points: fPts },
      { label: `S_${fourierN}(x)`, color: '#385acb', points: sPts },
    ];
    if (hPts.length) {
      series.push({ label: `k=${highlightK}`, color: '#ea580c', dashed: true, points: hPts });
    }
    return { series, xMin, xMax };
  }, [fourierCache, fourierN, highlightK, periodicExt]);

  return (
    <section id="workspace" className="workspace" aria-label={t.title}>
      <div className="workspace-top">
        <div>
          <span className="tag">{t.tag}</span>
          <h2>{t.title}</h2>
        </div>
        <span className="step-count">{t.modeBadge}</span>
      </div>

      <div className="submodule-tabs" role="tablist">
        {(['diff', 'integral', 'taylor', 'fourier', 'linalg_ode'] as LabMode[]).map((m) => (
          <button
            key={m}
            type="button"
            role="tab"
            aria-selected={labMode === m}
            className={`submodule-tab ${labMode === m ? 'active' : ''}`}
            onClick={() => {
              setLabMode(m);
              setError('');
              if (m === 'taylor' && expr === 'x^2') setExpr('exp(x)');
              if (m === 'integral') setExpr('x^2');
              if (m === 'fourier') {
                setExpr('x');
                void requestJson('/api/fourier/coefficients', {
                  method: 'POST',
                  headers: { 'Content-Type': 'application/json' },
                  body: JSON.stringify({ expression: 'x', terms: 5 }),
                }, t).then((res) => setFourierCache({ ...(res as FourierCache), expression: 'x' }));
              }
            }}
          >
            {t.tabs[m]}
          </button>
        ))}
      </div>

      {labMode === 'diff' && (
        <div>
          <div className="demo-bar">
            {['x^2', 'x^3 - 3*x', 'sin(x)', 'exp(x)', '1/x'].map((fn) => (
              <button
                key={fn}
                type="button"
                className="demo-pill"
                onClick={() => {
                  setExpr(fn);
                  if (fn === '1/x') {
                    setDeriv1('-1/x^2');
                    setDeriv2('2/x^3');
                    setCritPts([]);
                  }
                }}
              >
                {fn}
              </button>
            ))}
            <button type="button" className="secondary-button" onClick={() => void syncSymbolic()}>
              {t.refresh}
            </button>
          </div>
          <div className="param-grid">
            <label className="expr-field">
              {t.exprLabel}
              <input dir="ltr" value={expr} onChange={(e) => setExpr(e.target.value)} />
            </label>
            <label>
              {t.x0Label}: <strong dir="ltr">{x0.toFixed(1)}</strong>
              <input
                type="range"
                min={-3}
                max={3}
                step={0.1}
                value={x0}
                onChange={(e) => setX0(Number(e.target.value))}
              />
            </label>
          </div>
          <div className="calculation">
            <span>{t.tangentEq}:</span>
            <code dir="ltr">{diffData.tangentText}</code>
          </div>
          <MathPlot
            title={`f(x) = ${expr}`}
            series={diffData.series}
            markers={diffData.markers}
            xMin={-3.5}
            xMax={3.5}
          />
        </div>
      )}

      {labMode === 'integral' && (
        <div>
          <div className="demo-bar">
            <button
              type="button"
              className="demo-pill"
              onClick={() => {
                setExpr('x^2');
                setBoundA('0');
                setBoundB('1');
                setExactIntegral('1/3');
              }}
            >
              x² on [0, 1] (= 1/3)
            </button>
            <button type="button" className="secondary-button" onClick={() => void syncSymbolic()}>
              {t.refresh}
            </button>
          </div>
          <div className="param-grid">
            <label className="expr-field">
              {t.exprLabel}
              <input dir="ltr" value={expr} onChange={(e) => setExpr(e.target.value)} />
            </label>
            <label>
              {t.boundsA}
              <input dir="ltr" value={boundA} onChange={(e) => setBoundA(e.target.value)} />
            </label>
            <label>
              {t.boundsB}
              <input dir="ltr" value={boundB} onChange={(e) => setBoundB(e.target.value)} />
            </label>
            <label>
              {t.ruleLabel}
              <select value={riemannRule} onChange={(e) => setRiemannRule(e.target.value as RiemannRule)}>
                <option value="left">{t.ruleLeft}</option>
                <option value="right">{t.ruleRight}</option>
                <option value="midpoint">{t.ruleMid}</option>
              </select>
            </label>
            <label>
              {t.riemannN}: <strong dir="ltr">{riemannN}</strong>
              <input
                type="range"
                min={2}
                max={60}
                value={riemannN}
                onChange={(e) => setRiemannN(Number(e.target.value))}
              />
            </label>
          </div>
          <div className="calculation">
            <span>{t.exactIntegral}: <strong dir="ltr">{exactIntegral}</strong></span>
            <span>· {t.signedSum}: <strong dir="ltr">{integralData.signedSum.toFixed(5)}</strong></span>
            <span>· {t.geomArea}: <strong dir="ltr">{integralData.geometricSum.toFixed(5)}</strong></span>
          </div>
          <MathPlot
            title={`Riemann (${riemannRule}, n=${riemannN})`}
            series={[{ label: 'f(x)', color: '#385acb', points: integralData.fPts }]}
            rects={integralData.rects}
          />
        </div>
      )}

      {labMode === 'taylor' && (
        <div>
          <div className="demo-bar">
            <button type="button" className="demo-pill" onClick={() => setExpr('exp(x)')}>
              Taylor: exp(x)
            </button>
            <button type="button" className="demo-pill" onClick={() => setExpr('sin(x)/x')}>
              Limit: sin(x)/x
            </button>
            <button type="button" className="demo-pill warn" onClick={() => setExpr('1/x')}>
              Asymptote: 1/x
            </button>
            <button type="button" className="secondary-button" onClick={() => void syncSymbolic()}>
              {t.refresh}
            </button>
          </div>
          <div className="param-grid">
            <label className="expr-field">
              {t.exprLabel}
              <input dir="ltr" value={expr} onChange={(e) => setExpr(e.target.value)} />
            </label>
            <label>
              {t.degreeLabel}: <strong dir="ltr">{taylorDegree}</strong>
              <input
                type="range"
                min={0}
                max={12}
                value={taylorDegree}
                onChange={(e) => setTaylorDegree(Number(e.target.value))}
              />
            </label>
            <label>
              {t.x0Label}: <strong dir="ltr">{x0.toFixed(1)}</strong>
              <input
                type="range"
                min={-2.5}
                max={2.5}
                step={0.1}
                value={x0}
                onChange={(e) => setX0(Number(e.target.value))}
              />
            </label>
          </div>
          {(() => {
            const fx0 = evalExpressionAt(expr, x0);
            const tx0 = evalExpressionAt(taylorPoly, x0);
            const absErr = fx0 !== null && tx0 !== null ? Math.abs(fx0 - tx0).toExponential(2) : '—';
            return (
              <div className="calculation">
                <span>T_{taylorDegree}(x): <code dir="ltr">{taylorPoly}</code></span>
                <span>· {t.absError}: <strong dir="ltr">{absErr}</strong></span>
              </div>
            );
          })()}
          <MathPlot
            title={`f(x) vs. T_${taylorDegree}(x)`}
            series={[
              { label: 'f(x)', color: '#385acb', points: sampleExpression(expr, -3, 3, 141) },
              ...(expr !== '1/x'
                ? [
                    {
                      label: `T_${taylorDegree}(x)`,
                      color: '#16a34a',
                      dashed: true,
                      points: sampleExpression(taylorPoly, -3, 3, 141),
                    },
                  ]
                : []),
            ]}
            xMin={-3}
            xMax={3}
          />
          <p className="next-action">{t.taylorCaveat}</p>
        </div>
      )}

      {labMode === 'fourier' && (
        <div>
          <div className="demo-bar">
            {['x', 'abs(x)', 'x^2', 'sin(x)'].map((fn) => (
              <button
                key={fn}
                type="button"
                className="demo-pill"
                onClick={() => {
                  setExpr(fn);
                  void requestJson('/api/fourier/coefficients', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ expression: fn, terms: Math.min(20, Math.max(5, fourierN)) }),
                  }, t).then((res) => setFourierCache({ ...(res as FourierCache), expression: fn }));
                }}
              >
                f(x)={fn}
              </button>
            ))}
          </div>
          <div className="param-grid">
            <label>
              {t.harmonicsLabel}: <strong dir="ltr">{fourierN}</strong>
              <input
                type="range"
                min={1}
                max={20}
                value={fourierN}
                onChange={(e) => setFourierN(Number(e.target.value))}
              />
            </label>
            <label>
              {t.singleHarmonic}: <strong dir="ltr">{highlightK}</strong>
              <input
                type="range"
                min={0}
                max={fourierN}
                value={Math.min(highlightK, fourierN)}
                onChange={(e) => setHighlightK(Number(e.target.value))}
              />
            </label>
          </div>
          <div className="history-setting" style={{ marginBottom: 10 }}>
            <label>
              <input
                type="checkbox"
                checked={periodicExt}
                onChange={(e) => setPeriodicExt(e.target.checked)}
              />
              {t.periodicExt}
            </label>
          </div>
          {fourierData && (
            <MathPlot
              title={`Fourier S_${fourierN}(x) (${fourierCache?.parity})`}
              series={fourierData.series}
              xMin={fourierData.xMin}
              xMax={fourierData.xMax}
            />
          )}
        </div>
      )}

      {labMode === 'linalg_ode' && (
        <div>
          <div className="param-grid">
            {(['a₁₁', 'a₁₂', 'a₂₁', 'a₂₂'] as const).map((lbl, idx) => (
              <label key={lbl}>
                {lbl}
                <input
                  dir="ltr"
                  type="number"
                  step="0.5"
                  value={mat2[idx]}
                  onChange={(e) => {
                    const next: [number, number, number, number] = [...mat2] as [number, number, number, number];
                    next[idx] = Number(e.target.value) || 0;
                    setMat2(next);
                  }}
                />
              </label>
            ))}
          </div>
          {(() => {
            const [a, b, c, d] = mat2;
            const det = a * d - b * c;
            return (
              <>
                <div className="calculation">
                  <span>{t.detArea}: <strong dir="ltr">{det.toFixed(2)}</strong></span>
                  <span dir="ltr">A·e₁ = ({a}, {c}), A·e₂ = ({b}, {d})</span>
                </div>
                <MathPlot
                  title="2×2 Linear Transformation of Unit Square"
                  polygons={[
                    {
                      points: [[0, 0], [1, 0], [1, 1], [0, 1]],
                      fill: 'rgba(148,163,184,0.18)',
                      stroke: '#94a3b8',
                    },
                    {
                      points: [[0, 0], [a, c], [a + b, c + d], [b, d]],
                      fill: det >= 0 ? 'rgba(56,90,203,0.22)' : 'rgba(220,38,38,0.20)',
                      stroke: det >= 0 ? '#385acb' : '#dc2626',
                    },
                  ]}
                  vectors={[
                    { x1: 1, y1: 0, label: 'e₁', color: '#94a3b8', dashed: true },
                    { x1: 0, y1: 1, label: 'e₂', color: '#94a3b8', dashed: true },
                    { x1: a, y1: c, label: 'A·e₁', color: '#385acb' },
                    { x1: b, y1: d, label: 'A·e₂', color: '#16a34a' },
                  ]}
                  xMin={-3}
                  xMax={4}
                  yMin={-3}
                  yMax={4}
                />
              </>
            );
          })()}

          <div className="param-grid" style={{ marginTop: 14 }}>
            <label className="expr-field">
              {t.odeCand}
              <input dir="ltr" value={odeCand} onChange={(e) => setOdeCand(e.target.value)} />
            </label>
            <label>
              IC x₀
              <input dir="ltr" type="number" value={odeIcX} onChange={(e) => setOdeIcX(Number(e.target.value) || 0)} />
            </label>
            <label>
              IC y(x₀)
              <input dir="ltr" type="number" value={odeIcY} onChange={(e) => setOdeIcY(Number(e.target.value) || 0)} />
            </label>
          </div>
          <MathPlot
            title={`ODE Candidate y(x) = ${odeCand}`}
            series={[{ label: 'y(x)', color: '#7c3aed', points: sampleExpression(odeCand, -2.5, 2.5, 121) }]}
            markers={[{ x: odeIcX, y: odeIcY, label: `IC (${odeIcX},${odeIcY})`, color: '#ea580c' }]}
            xMin={-2.5}
            xMax={2.5}
          />
        </div>
      )}

      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}
    </section>
  );
}
