import React, { useState } from 'react';
import { requestJson } from '../api-response.js';
import type { Language } from '../calculus-data.js';
import { MathPlot } from './MathPlot.js';

interface FourierSample {
  x: number;
  partial_sum: number | null;
  function: number | null;
}

interface FourierSeriesResponse {
  interval: string;
  convention: string;
  a0: string;
  constant_term: string;
  an: string[];
  bn: string[];
  parity: string;
  partial_sum: string;
  samples: FourierSample[];
}

interface FourierVerifyResponse {
  verdict: 'correct' | 'incorrect' | 'inconclusive';
  verified: boolean;
  mismatches: string[];
  terms_checked: number;
  parity: string;
  expected: { a0: string; constant_term: string; an: string[]; bn: string[] } | null;
  explanation: string;
  hint: string | null;
  domain: string;
}

const F_COPY = {
  en: {
    tag: 'FOURIER ANALYSIS · [-π, π]',
    title: 'Fourier Series & Coefficients',
    exprLabel: 'Periodic function f(x) on [-π, π]',
    termsLabel: 'Harmonics N (1–20)',
    verifyToggle: 'Check my coefficients (a₀, aₙ, bₙ) with 3-level hints',
    hintLevel: 'Hint detail',
    level1: 'Conceptual',
    level2: 'Rule',
    level3: 'Worked step',
    a0Label: 'a₀ (note: constant term is a₀/2)',
    anLabel: 'aₙ (comma-separated)',
    bnLabel: 'bₙ (comma-separated)',
    compute: 'Compute Fourier series & plot',
    verifyBtn: 'Check my coefficients',
    revealSolution: 'Reveal expected coefficients',
    running: 'Computing…',
    demoWrong: 'Demo: x (wrong bₙ)',
    parity: 'Parity',
    constTerm: 'Constant term a₀/2',
    partialSum: 'Canonical partial sum',
    plotTitle: 'f(x) vs. Fourier partial sum S_N(x) on [-π, π] (periodic jump / Gibbs near ±π)',
    verified: 'SYMBOLICALLY VERIFIED',
    revisit: 'REVIEW THIS STEP',
    hint: 'A hint, without the answer',
    expectedTitle: 'Expected Fourier coefficients',
    convergenceNote:
      'Rigor note: coefficient equality does not establish pointwise convergence at discontinuities (Gibbs phenomenon) or uniform convergence; L² convergence holds for square-integrable functions on [-π, π].',
    limits:
      'Convention: f(x) ~ a₀/2 + Σ(aₙ cos(nx) + bₙ sin(nx)) on [-π, π] (1–20 harmonics). Non-integrable functions are rejected.',
    networkError: 'Service unavailable.',
    timeoutError: 'Computation timed out.',
    busyError: 'Service busy.',
    invalidError: 'Invalid Fourier input.',
  },
  fr: {
    tag: 'ANALYSE DE FOURIER · [-π, π]',
    title: 'Séries & Coefficients de Fourier',
    exprLabel: 'Fonction périodique f(x) sur [-π, π]',
    termsLabel: 'Harmoniques N (1–20)',
    verifyToggle: 'Vérifier mes coefficients (a₀, aₙ, bₙ) avec 3 niveaux d’indices',
    hintLevel: 'Détail de l’indice',
    level1: 'Concept',
    level2: 'Règle',
    level3: 'Étape détaillée',
    a0Label: 'a₀ (attention : le terme constant vaut a₀/2)',
    anLabel: 'aₙ (séparés par des virgules)',
    bnLabel: 'bₙ (séparés par des virgules)',
    compute: 'Calculer la série & tracer',
    verifyBtn: 'Vérifier mes coefficients',
    revealSolution: 'Afficher les coefficients attendus',
    running: 'Calcul…',
    demoWrong: 'Démo : x (bₙ faux)',
    parity: 'Parité',
    constTerm: 'Terme constant a₀/2',
    partialSum: 'Somme partielle canonique',
    plotTitle: 'f(x) vs. somme partielle S_N(x) sur [-π, π] (saut périodique / Gibbs près de ±π)',
    verified: 'VÉRIFIÉ SYMBOLIQUEMENT',
    revisit: 'ÉTAPE À REVOIR',
    hint: 'Un indice, sans la réponse',
    expectedTitle: 'Coefficients de Fourier attendus',
    convergenceNote:
      'Rigueur : l’égalité des coefficients n’implique ni la convergence ponctuelle aux discontinuités (phénomène de Gibbs), ni la convergence uniforme ; la convergence L² s’applique aux fonctions de carré intégrable sur [-π, π].',
    limits:
      'Convention : f(x) ~ a₀/2 + Σ(aₙ cos(nx) + bₙ sin(nx)) sur [-π, π] (1–20 harmoniques). Les fonctions non intégrables sont rejetées.',
    networkError: 'Service indisponible.',
    timeoutError: 'Calcul expiré.',
    busyError: 'Service occupé.',
    invalidError: 'Entrée de Fourier invalide.',
  },
  ar: {
    tag: 'تحليل فورييه · [-π, π]',
    title: 'متسلسلات ومعاملات فورييه',
    exprLabel: 'الدالة الدورية f(x) على [-π, π]',
    termsLabel: 'عدد التوافقيات N (1–20)',
    verifyToggle: 'التحقق من معاملاتي (a₀, aₙ, bₙ) مع 3 مستويات تلميح',
    hintLevel: 'تفصيل التلميح',
    level1: 'مفاهيمي',
    level2: 'قاعدة',
    level3: 'خطوة مفصلة',
    a0Label: 'a₀ (تنبيه: الحد الثابت هو a₀/2)',
    anLabel: 'aₙ (مفصولة بفاصلة)',
    bnLabel: 'bₙ (مفصولة بفاصلة)',
    compute: 'احسب المتسلسلة وارسم',
    verifyBtn: 'تحقق من المعاملات',
    revealSolution: 'إظهار المعاملات المتوقعة',
    running: 'جارٍ الحساب…',
    demoWrong: 'عرض: x (bₙ خاطئ)',
    parity: 'الزوجية/الفردية',
    constTerm: 'الحد الثابت a₀/2',
    partialSum: 'المجموع الجزئي القانوني',
    plotTitle: 'مقارنة f(x) مع S_N(x) على [-π, π] (ظاهرة غيبس قرب ±π)',
    verified: 'تم التحقق الرمزي',
    revisit: 'راجع هذه الخطوة',
    hint: 'تلميح دون كشف الإجابة',
    expectedTitle: 'معاملات فورييه المتوقعة',
    convergenceNote:
      'ملاحظة علمية: تساوي المعاملات لا يعني التقارب النقطي عند الانقطاعات (ظاهرة غيبس) ولا التقارب المنتظم؛ التقارب في L² يتحقق للدوال القابلة للتكامل المربع على [-π, π].',
    limits:
      'الاصطلاح: f(x) ~ a₀/2 + Σ(aₙ cos(nx) + bₙ sin(nx)) على [-π, π] (1–20 توافقية).',
    networkError: 'الخدمة غير متاحة.',
    timeoutError: 'انتهت مهلة الحساب.',
    busyError: 'الخدمة مشغولة.',
    invalidError: 'مدخلات فورييه غير صالحة.',
  },
} as const;

const REFERENCE_FUNCS = ['1', 'sin(x)', 'cos(x)', 'x', 'x^2', 'abs(x)'] as const;

export function FourierWorkspace({ language }: { language: Language }) {
  const t = F_COPY[language];
  const [expression, setExpression] = useState('x');
  const [terms, setTerms] = useState(5);
  const [verifyMode, setVerifyMode] = useState(false);
  const [hintLevel, setHintLevel] = useState(1);
  const [a0, setA0] = useState('0');
  const [anText, setAnText] = useState('0, 0, 0');
  const [bnText, setBnText] = useState('2, -1, 2/3');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [seriesRes, setSeriesRes] = useState<FourierSeriesResponse | null>(null);
  const [verifyRes, setVerifyRes] = useState<FourierVerifyResponse | null>(null);

  async function submitAction(revealAnswer = false) {
    setLoading(true);
    setError('');
    if (!revealAnswer) {
      setSeriesRes(null);
      setVerifyRes(null);
    }
    try {
      if (verifyMode) {
        const an = anText.split(',').map((s) => s.trim()).filter(Boolean);
        const bn = bnText.split(',').map((s) => s.trim()).filter(Boolean);
        const data = (await requestJson(
          '/api/fourier/verify-series',
          {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              expression,
              a0,
              an,
              bn,
              language,
              hint_level: hintLevel,
              reveal_answer: revealAnswer,
            }),
          },
          t
        )) as FourierVerifyResponse;
        setVerifyRes(data);
      } else {
        const data = (await requestJson(
          '/api/fourier/series',
          {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ expression, terms, samples: 61 }),
          },
          t
        )) as FourierSeriesResponse;
        setSeriesRes(data);
      }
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
          N={terms} <span>/ 20</span>
        </span>
      </div>

      <div className="demo-bar">
        {REFERENCE_FUNCS.map((fn) => (
          <button
            key={fn}
            type="button"
            className="demo-pill"
            onClick={() => {
              setExpression(fn);
              setVerifyMode(false);
              setSeriesRes(null);
              setVerifyRes(null);
              setError('');
            }}
          >
            f(x)={fn}
          </button>
        ))}
        <button
          type="button"
          className="demo-pill warn"
          onClick={() => {
            setExpression('x');
            setVerifyMode(true);
            setA0('0');
            setAnText('0, 0, 0');
            setBnText('1, 1, 1');
            setSeriesRes(null);
            setVerifyRes(null);
            setError('');
          }}
        >
          {t.demoWrong}
        </button>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          void submitAction(false);
        }}
      >
        <div className="param-grid">
          <label className="expr-field">
            {t.exprLabel}
            <input
              dir="ltr"
              value={expression}
              onChange={(e) => setExpression(e.target.value)}
              required
              maxLength={240}
            />
          </label>
          {!verifyMode && (
            <label>
              {t.termsLabel}
              <input
                dir="ltr"
                type="number"
                min={1}
                max={20}
                value={terms}
                onChange={(e) => setTerms(Math.min(20, Math.max(1, Number(e.target.value) || 1)))}
              />
            </label>
          )}
        </div>

        <div className="history-setting" style={{ marginBottom: 12 }}>
          <label>
            <input
              type="checkbox"
              checked={verifyMode}
              onChange={(e) => {
                setVerifyMode(e.target.checked);
                setSeriesRes(null);
                setVerifyRes(null);
              }}
            />
            {t.verifyToggle}
          </label>
        </div>

        {verifyMode && (
          <>
            <div className="param-grid">
              <label>
                {t.a0Label}
                <input dir="ltr" value={a0} onChange={(e) => setA0(e.target.value)} required />
              </label>
              <label>
                {t.anLabel}
                <input dir="ltr" value={anText} onChange={(e) => setAnText(e.target.value)} required />
              </label>
              <label>
                {t.bnLabel}
                <input dir="ltr" value={bnText} onChange={(e) => setBnText(e.target.value)} required />
              </label>
            </div>
            <div className="hint-level">
              <label htmlFor="fourier-hint-level">{t.hintLevel}</label>
              <select
                id="fourier-hint-level"
                value={hintLevel}
                onChange={(e) => setHintLevel(Number(e.target.value))}
              >
                <option value={1}>{t.level1}</option>
                <option value={2}>{t.level2}</option>
                <option value={3}>{t.level3}</option>
              </select>
            </div>
          </>
        )}

        <button className="primary-button" type="submit" disabled={loading}>
          {loading ? t.running : verifyMode ? t.verifyBtn : t.compute}
          <span aria-hidden="true">↗</span>
        </button>
      </form>

      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}

      {verifyRes && (
        <section
          className={`result ${verifyRes.verified ? 'correct' : 'incorrect'}`}
          aria-live="polite"
        >
          <div className="result-title">
            <span className="result-icon">{verifyRes.verified ? '✓' : '↗'}</span>
            <div>
              <span className="result-label">{verifyRes.verified ? t.verified : t.revisit}</span>
              <h3>{verifyRes.explanation}</h3>
            </div>
          </div>

          {!verifyRes.verified && verifyRes.hint && (
            <div className="hint">
              <span className="hint-bulb">✳</span>
              <div>
                <b>{t.hint}</b>
                <p>{verifyRes.hint}</p>
              </div>
            </div>
          )}

          {!verifyRes.verified && verifyRes.expected === null && (
            <div className="reveal-row">
              <span />
              <button
                type="button"
                className="secondary-button"
                disabled={loading}
                onClick={() => void submitAction(true)}
              >
                {t.revealSolution}
              </button>
            </div>
          )}

          {verifyRes.expected && (
            <div className="calculation revealed-box" dir="ltr">
              <span>{t.expectedTitle}:</span>
              <code>
                a₀={verifyRes.expected.a0} (a₀/2={verifyRes.expected.constant_term}), aₙ=[
                {verifyRes.expected.an.join(', ')}], bₙ=[{verifyRes.expected.bn.join(', ')}]
              </code>
            </div>
          )}
        </section>
      )}

      {seriesRes && (
        <section className="result correct" aria-live="polite">
          <div className="calculation">
            <span>{t.parity}:</span>
            <strong dir="ltr">{seriesRes.parity}</strong>
            <span>· {t.constTerm}:</span>
            <code dir="ltr">{seriesRes.constant_term}</code>
          </div>
          <div className="calculation" style={{ marginTop: 8 }}>
            <span dir="ltr">a₀ = {seriesRes.a0}</span>
            <span dir="ltr">aₙ = [{seriesRes.an.join(', ')}]</span>
            <span dir="ltr">bₙ = [{seriesRes.bn.join(', ')}]</span>
          </div>
          <div className="calculation" style={{ marginTop: 8 }}>
            <span>{t.partialSum}</span>
            <code dir="ltr">{seriesRes.partial_sum}</code>
          </div>
          <MathPlot
            title={t.plotTitle}
            series={[
              {
                label: 'f(x)',
                color: '#64748b',
                dashed: true,
                points: seriesRes.samples.map((s) => ({ x: s.x, y: s.function })),
              },
              {
                label: `S_${terms}(x)`,
                color: '#385acb',
                points: seriesRes.samples.map((s) => ({ x: s.x, y: s.partial_sum })),
              },
            ]}
          />
          <p className="next-action">{t.convergenceNote}</p>
        </section>
      )}

      <div className="privacy-note">
        <span>◈</span> {t.limits}
      </div>
    </section>
  );
}
