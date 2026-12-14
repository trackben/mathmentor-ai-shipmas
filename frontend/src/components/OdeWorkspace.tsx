import React, { useState } from 'react';
import { requestJson } from '../api-response.js';
import type { Language } from '../calculus-data.js';

type OdeMode = 'first_order' | 'second_order';

interface OdeResponse {
  task: string;
  verdict: 'correct' | 'incorrect' | 'inconclusive';
  verified: boolean;
  residual: string;
  initial_conditions: Array<{ order: number; point: string; verdict: string }>;
  solution_kind: string;
  explanation: string;
  hint: string | null;
  method: string;
}

const O_COPY = {
  en: {
    tag: 'ORDINARY DIFFERENTIAL EQUATIONS · SUBSTITUTION VERIFIER',
    title: 'ODE Substitution Verifier',
    modeFirst: "1st Order: y' = f(x, y)",
    modeSecond: "2nd Order: a·y'' + b·y' + c·y = g(x)",
    rhsLabel: 'Right-hand side f(x, y)',
    proposedLabel: 'Proposed solution y(x)',
    icPoint: 'IC x₀ (optional)',
    icValue: 'IC y(x₀) (optional)',
    aLabel: 'a',
    bLabel: 'b',
    cLabel: 'c',
    forcingLabel: 'Forcing g(x)',
    hintLevel: 'Hint detail',
    level1: 'Conceptual',
    level2: 'Rule',
    level3: 'Worked step',
    verifyBtn: 'Verify by substitution',
    running: 'Verifying…',
    verified: 'SYMBOLICALLY VERIFIED',
    revisit: 'REVIEW THIS STEP',
    hint: 'A hint, without the answer',
    residual: 'Symbolic residual',
    icStatus: 'Initial conditions',
    kindLabel: 'Scope',
    particular: 'Particular solution (with IC)',
    candidate: 'Candidate solution (no IC)',
    limits:
      'Verification only (no general ODE solver): checks y(x) by exact symbolic substitution and initial conditions.',
    networkError: 'Service unavailable.',
    timeoutError: 'Computation timed out.',
    busyError: 'Service busy.',
    invalidError: 'Invalid ODE input.',
  },
  fr: {
    tag: 'ÉQUATIONS DIFFÉRENTIELLES · VÉRIFICATION PAR SUBSTITUTION',
    title: 'Vérificateur d’EDO par substitution',
    modeFirst: "1er ordre : y' = f(x, y)",
    modeSecond: "2nd ordre : a·y'' + b·y' + c·y = g(x)",
    rhsLabel: 'Second membre f(x, y)',
    proposedLabel: 'Solution proposée y(x)',
    icPoint: 'CI x₀ (optionnel)',
    icValue: 'CI y(x₀) (optionnel)',
    aLabel: 'a',
    bLabel: 'b',
    cLabel: 'c',
    forcingLabel: 'Forçage g(x)',
    hintLevel: 'Détail de l’indice',
    level1: 'Concept',
    level2: 'Règle',
    level3: 'Étape détaillée',
    verifyBtn: 'Vérifier par substitution',
    running: 'Vérification…',
    verified: 'VÉRIFIÉ SYMBOLIQUEMENT',
    revisit: 'ÉTAPE À REVOIR',
    hint: 'Un indice, sans la réponse',
    residual: 'Résidu symbolique',
    icStatus: 'Conditions initiales',
    kindLabel: 'Nature',
    particular: 'Solution particulière (avec CI)',
    candidate: 'Solution candidate (sans CI)',
    limits:
      'Vérification uniquement (pas de solveur général d’EDO) : teste y(x) par substitution symbolique exacte et conditions initiales.',
    networkError: 'Service indisponible.',
    timeoutError: 'Calcul expiré.',
    busyError: 'Service occupé.',
    invalidError: 'Entrée EDO invalide.',
  },
  ar: {
    tag: 'المعادلات التفاضلية · تحقق بالتعويض فقط',
    title: 'التحقق من المعادلات التفاضلية بالتعويض',
    modeFirst: "الرتبة الأولى: y' = f(x, y)",
    modeSecond: "الرتبة الثانية: a·y'' + b·y' + c·y = g(x)",
    rhsLabel: 'الطرف الأيمن f(x, y)',
    proposedLabel: 'الحل المقترح y(x)',
    icPoint: 'شرط ابتدائي x₀ (اختياري)',
    icValue: 'شرط ابتدائي y(x₀) (اختياري)',
    aLabel: 'a',
    bLabel: 'b',
    cLabel: 'c',
    forcingLabel: 'الحد g(x)',
    hintLevel: 'تفصيل التلميح',
    level1: 'مفاهيمي',
    level2: 'قاعدة',
    level3: 'خطوة مفصلة',
    verifyBtn: 'تحقق بالتعويض',
    running: 'جارٍ التحقق…',
    verified: 'تم التحقق الرمزي',
    revisit: 'راجع هذه الخطوة',
    hint: 'تلميح دون كشف الإجابة',
    residual: 'الباقي الرمزي',
    icStatus: 'الشروط الابتدائية',
    kindLabel: 'النوع',
    particular: 'حل خاص (بشرط ابتدائي)',
    candidate: 'حل مرشح (دون شرط ابتدائي)',
    limits:
      'تحقق بالتعويض فقط (لا يوجد حلال عام للمعادلات التفاضلية): يفحص y(x) بالتعويض الرمزي الدقيق والشروط الابتدائية.',
    networkError: 'الخدمة غير متاحة.',
    timeoutError: 'انتهت مهلة الحساب.',
    busyError: 'الخدمة مشغولة.',
    invalidError: 'مدخلات غير صالحة.',
  },
} as const;

export function OdeWorkspace({ language }: { language: Language }) {
  const t = O_COPY[language];
  const [odeMode, setOdeMode] = useState<OdeMode>('first_order');
  const [rhs, setRhs] = useState('y');
  const [a, setA] = useState('1');
  const [b, setB] = useState('0');
  const [c, setC] = useState('1');
  const [forcing, setForcing] = useState('0');
  const [proposed, setProposed] = useState('exp(x)');
  const [icPoint, setIcPoint] = useState('0');
  const [icValue, setIcValue] = useState('1');
  const [hintLevel, setHintLevel] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [res, setRes] = useState<OdeResponse | null>(null);

  function loadFirstDemo(nextRhs: string, nextProp: string, p = '0', v = '1') {
    setOdeMode('first_order');
    setRhs(nextRhs);
    setProposed(nextProp);
    setIcPoint(p);
    setIcValue(v);
    setRes(null);
    setError('');
  }

  function loadSecondDemo(
    na: string,
    nb: string,
    nc: string,
    nf: string,
    nextProp: string,
    p = '',
    v = ''
  ) {
    setOdeMode('second_order');
    setA(na);
    setB(nb);
    setC(nc);
    setForcing(nf);
    setProposed(nextProp);
    setIcPoint(p);
    setIcValue(v);
    setRes(null);
    setError('');
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError('');
    setRes(null);
    try {
      const initial_conditions =
        icPoint.trim() && icValue.trim() ? [{ point: icPoint, value: icValue, order: 0 }] : [];
      const url =
        odeMode === 'first_order'
          ? '/api/ode/verify-first-order'
          : '/api/ode/verify-constant-coefficients';
      const body =
        odeMode === 'first_order'
          ? { rhs, proposed, initial_conditions, language, hint_level: hintLevel }
          : { a, b, c, forcing, proposed, initial_conditions, language, hint_level: hintLevel };
      const data = (await requestJson(
        url,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        },
        t
      )) as OdeResponse;
      setRes(data);
    } catch (err) {
      setError(
        err instanceof TypeError ? t.networkError : err instanceof Error ? err.message : t.networkError
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <section id="workspace" className="workspace" aria-label={t.title}>
      <div className="workspace-top">
        <div>
          <span className="tag">{t.tag}</span>
          <h2>{t.title}</h2>
        </div>
        <span className="step-count" dir="ltr">
          ODE <span>SUB</span>
        </span>
      </div>

      <div className="submodule-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={odeMode === 'first_order'}
          className={`submodule-tab ${odeMode === 'first_order' ? 'active' : ''}`}
          onClick={() => {
            setOdeMode('first_order');
            setRes(null);
          }}
        >
          {t.modeFirst}
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={odeMode === 'second_order'}
          className={`submodule-tab ${odeMode === 'second_order' ? 'active' : ''}`}
          onClick={() => {
            setOdeMode('second_order');
            setRes(null);
          }}
        >
          {t.modeSecond}
        </button>
      </div>

      <div className="demo-bar">
        <button type="button" className="demo-pill" onClick={() => loadFirstDemo('y', 'exp(x)', '0', '1')}>
          y&apos;=y (ok)
        </button>
        <button
          type="button"
          className="demo-pill warn"
          onClick={() => loadFirstDemo('y', 'x^2', '0', '1')}
        >
          y&apos;=y (wrong)
        </button>
        <button
          type="button"
          className="demo-pill"
          onClick={() => loadFirstDemo('-2*y', 'exp(-2*x)', '0', '1')}
        >
          y&apos;+2y=0
        </button>
        <button
          type="button"
          className="demo-pill"
          onClick={() => loadFirstDemo('x - y', 'x - 1 + exp(-x)', '0', '0')}
        >
          y&apos;+y=x
        </button>
        <button
          type="button"
          className="demo-pill"
          onClick={() => loadSecondDemo('1', '0', '1', '0', 'cos(x)', '0', '1')}
        >
          y&apos;&apos;+y=0
        </button>
        <button
          type="button"
          className="demo-pill"
          onClick={() => loadSecondDemo('1', '-3', '2', '0', 'exp(x) + exp(2*x)', '', '')}
        >
          y&apos;&apos;-3y&apos;+2y=0
        </button>
        <button
          type="button"
          className="demo-pill"
          onClick={() => loadSecondDemo('1', '0', '1', 'cos(x)', 'x*sin(x)/2', '0', '0')}
        >
          y&apos;&apos;+y=cos(x)
        </button>
      </div>

      <form onSubmit={handleSubmit}>
        {odeMode === 'first_order' ? (
          <div className="param-grid">
            <label className="expr-field">
              {t.rhsLabel}
              <input dir="ltr" value={rhs} onChange={(e) => setRhs(e.target.value)} required />
            </label>
          </div>
        ) : (
          <div className="param-grid">
            <label>
              {t.aLabel}
              <input dir="ltr" value={a} onChange={(e) => setA(e.target.value)} required />
            </label>
            <label>
              {t.bLabel}
              <input dir="ltr" value={b} onChange={(e) => setB(e.target.value)} required />
            </label>
            <label>
              {t.cLabel}
              <input dir="ltr" value={c} onChange={(e) => setC(e.target.value)} required />
            </label>
            <label>
              {t.forcingLabel}
              <input dir="ltr" value={forcing} onChange={(e) => setForcing(e.target.value)} required />
            </label>
          </div>
        )}

        <div className="param-grid">
          <label className="expr-field">
            {t.proposedLabel}
            <input dir="ltr" value={proposed} onChange={(e) => setProposed(e.target.value)} required />
          </label>
          <label>
            {t.icPoint}
            <input dir="ltr" value={icPoint} onChange={(e) => setIcPoint(e.target.value)} />
          </label>
          <label>
            {t.icValue}
            <input dir="ltr" value={icValue} onChange={(e) => setIcValue(e.target.value)} />
          </label>
        </div>

        <div className="hint-level">
          <label htmlFor="ode-hint-level">{t.hintLevel}</label>
          <select
            id="ode-hint-level"
            value={hintLevel}
            onChange={(e) => setHintLevel(Number(e.target.value))}
          >
            <option value={1}>{t.level1}</option>
            <option value={2}>{t.level2}</option>
            <option value={3}>{t.level3}</option>
          </select>
        </div>

        <button className="primary-button" type="submit" disabled={loading}>
          {loading ? t.running : t.verifyBtn}
          <span aria-hidden="true">↗</span>
        </button>
      </form>

      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}

      {res && (
        <section
          className={`result ${res.verified ? 'correct' : 'incorrect'}`}
          aria-live="polite"
        >
          <div className="result-title">
            <span className="result-icon">{res.verified ? '✓' : '↗'}</span>
            <div>
              <span className="result-label">{res.verified ? t.verified : t.revisit}</span>
              <h3>{res.explanation}</h3>
            </div>
          </div>

          <div className="calculation" style={{ marginTop: 10 }}>
            <span>{t.residual}:</span>
            <code dir="ltr">{res.residual}</code>
            <span>· {t.kindLabel}:</span>
            <span>{res.solution_kind === 'particular_solution' ? t.particular : t.candidate}</span>
          </div>

          {res.initial_conditions.length > 0 && (
            <div className="calculation" style={{ marginTop: 8 }}>
              <span>{t.icStatus}:</span>
              {res.initial_conditions.map((ic, idx) => (
                <code key={idx} dir="ltr">
                  y({ic.point}) → {ic.verdict}
                </code>
              ))}
            </div>
          )}

          {!res.verified && res.hint && (
            <div className="hint">
              <span className="hint-bulb">✳</span>
              <div>
                <b>{t.hint}</b>
                <p>{res.hint}</p>
              </div>
            </div>
          )}
        </section>
      )}

      <div className="privacy-note">
        <span>◈</span> {t.limits}
      </div>
    </section>
  );
}
