import React, { useState } from 'react';
import katex from 'katex';
import { requestJson } from '../api-response.js';
import type { Language } from '../calculus-data.js';
import {
  KatexMatrix,
  MatrixEditor,
  MatrixGrid,
  resizeMatrixGrid,
  scalarToLatex,
} from './MatrixEditor.js';

type LinearOp =
  | 'determinant'
  | 'inverse'
  | 'rank'
  | 'transpose'
  | 'ref'
  | 'rref'
  | 'add'
  | 'subtract'
  | 'multiply'
  | 'scalar_multiply'
  | 'solve'
  | 'eigen';

interface EigenPair {
  eigenvalue: string;
  is_real: boolean;
  algebraic_multiplicity: number;
  geometric_multiplicity: number;
  eigenvectors: string[][];
}

interface GaussStep {
  op: string;
  matrix: string[][];
}

function KatexExpr({ expr }: { expr: string }) {
  return (
    <span
      className="math"
      dir="ltr"
      dangerouslySetInnerHTML={{
        __html: katex.renderToString(scalarToLatex(expr), { throwOnError: false, trust: false }),
      }}
    />
  );
}

const VERIFIABLE_OPS = new Set<LinearOp>([
  'add',
  'subtract',
  'multiply',
  'scalar_multiply',
  'transpose',
  'inverse',
  'determinant',
  'rank',
  'rref',
  'solve',
]);

const L_COPY = {
  en: {
    tag: 'LINEAR ALGEBRA · EXACT RATIONALS (MAX 8×8)',
    title: 'University Linear Algebra',
    opLabel: 'Operation',
    rowsLabel: 'Rows',
    colsLabel: 'Cols',
    scalarLabel: 'Scalar k',
    fieldLabel: 'Field',
    fieldReal: 'Real (ℝ)',
    fieldComplex: 'Complex (ℂ)',
    verifyToggle: 'Check my answer (with 3-level hints)',
    hintLevel: 'Hint detail',
    level1: 'Conceptual',
    level2: 'Rule',
    level3: 'Worked step',
    matrixA: 'Matrix A',
    matrixB: 'Matrix B',
    vectorB: 'Right-hand side B',
    proposedMatrix: 'Your proposed matrix',
    proposedScalar: 'Your proposed value',
    proposedSystem: 'Your proposed solution X (comma-separated, e.g. 1 - 2*t_1, t_1 or inconsistent)',
    run: 'Compute exact result',
    verifyBtn: 'Check my answer',
    revealSolution: 'Reveal solution',
    running: 'Computing…',
    pasteHint: 'Supports fractions (1/2) and spreadsheet/matrix paste.',
    demoDet: 'Det [[2,1],[3,4]]',
    demoInvWrong: 'Inverse (wrong demo)',
    demoSingular: 'Singular [[1,2],[2,4]]',
    demoSysUnique: 'System: unique',
    demoSysIncomp: 'System: inconsistent',
    demoSysInf: 'System: ∞ solutions',
    demoEigen: 'Eigenvalues (≤4×4)',
    demoNonDiag: 'Non-diagonalizable',
    verified: 'SYMBOLICALLY VERIFIED',
    revisit: 'REVIEW THIS STEP',
    hint: 'A hint, without the answer',
    stepsTitle: 'Gaussian / Gauss-Jordan steps',
    expectedTitle: 'Expected symbolic result',
    charPoly: 'Characteristic polynomial',
    diagonalizable: 'Diagonalizable',
    yes: 'Yes',
    no: 'No',
    ranks: 'Ranks',
    freeVars: 'Free variables',
    parametric: 'Parametric solution',
    noSolution: 'Inconsistent system (no solution).',
    limits: 'Bounded to max 8×8 matrices (eigenvalues bounded to 4×4) with exact SymPy rational arithmetic.',
    ops: {
      determinant: 'Determinant',
      inverse: 'Inverse (A⁻¹)',
      rank: 'Rank',
      transpose: 'Transpose (Aᵀ)',
      ref: 'Row Echelon Form (REF)',
      rref: 'Gauss-Jordan (RREF)',
      add: 'Addition (A + B)',
      subtract: 'Subtraction (A − B)',
      multiply: 'Multiplication (A × B)',
      scalar_multiply: 'Scalar mult. (k · A)',
      solve: 'Linear System (AX = B)',
      eigen: 'Eigenvalues & Diagonalizability',
    },
    networkError: 'The mathematics service is unavailable.',
    timeoutError: 'Computation timed out.',
    busyError: 'Service busy.',
    invalidError: 'Invalid matrix dimensions or entries.',
  },
  fr: {
    tag: 'ALGÈBRE LINÉAIRE · RATIONNELS EXACTS (MAX 8×8)',
    title: 'Algèbre Linéaire Universitaire',
    opLabel: 'Opération',
    rowsLabel: 'Lignes',
    colsLabel: 'Colonnes',
    scalarLabel: 'Scalaire k',
    fieldLabel: 'Corps',
    fieldReal: 'Réel (ℝ)',
    fieldComplex: 'Complexe (ℂ)',
    verifyToggle: 'Vérifier ma réponse (avec indices à 3 niveaux)',
    hintLevel: 'Détail de l’indice',
    level1: 'Concept',
    level2: 'Règle',
    level3: 'Étape détaillée',
    matrixA: 'Matrice A',
    matrixB: 'Matrice B',
    vectorB: 'Second membre B',
    proposedMatrix: 'Votre matrice proposée',
    proposedScalar: 'Votre valeur proposée',
    proposedSystem: 'Solution X proposée (séparée par virgules, ex. 1 - 2*t_1, t_1 ou inconsistent)',
    run: 'Calculer exactement',
    verifyBtn: 'Vérifier ma réponse',
    revealSolution: 'Afficher la solution',
    running: 'Calcul…',
    pasteHint: 'Accepte les fractions (1/2) et le collage tableur/matrice.',
    demoDet: 'Dét [[2,1],[3,4]]',
    demoInvWrong: 'Inverse (démo fausse)',
    demoSingular: 'Singulière [[1,2],[2,4]]',
    demoSysUnique: 'Système : unique',
    demoSysIncomp: 'Système : incompatible',
    demoSysInf: 'Système : ∞ solutions',
    demoEigen: 'Valeurs propres (≤4×4)',
    demoNonDiag: 'Non diagonalisable',
    verified: 'VÉRIFIÉ SYMBOLIQUEMENT',
    revisit: 'ÉTAPE À REVOIR',
    hint: 'Un indice, sans la réponse',
    stepsTitle: 'Étapes de Gauss / Gauss-Jordan',
    expectedTitle: 'Résultat symbolique attendu',
    charPoly: 'Polynôme caractéristique',
    diagonalizable: 'Diagonalisable',
    yes: 'Oui',
    no: 'Non',
    ranks: 'Rangs',
    freeVars: 'Variables libres',
    parametric: 'Solution paramétrique',
    noSolution: 'Système incompatible (aucune solution).',
    limits: 'Limité aux matrices 8×8 max (valeurs propres ≤ 4×4) avec calcul rationnel exact via SymPy.',
    ops: {
      determinant: 'Déterminant',
      inverse: 'Inverse (A⁻¹)',
      rank: 'Rang',
      transpose: 'Transposée (Aᵀ)',
      ref: 'Réduction échelonnée (REF)',
      rref: 'Gauss-Jordan (RREF)',
      add: 'Addition (A + B)',
      subtract: 'Soustraction (A − B)',
      multiply: 'Multiplication (A × B)',
      scalar_multiply: 'Produit scalaire (k · A)',
      solve: 'Système linéaire (AX = B)',
      eigen: 'Valeurs propres & diagonalisabilité',
    },
    networkError: 'Service indisponible.',
    timeoutError: 'Calcul expiré.',
    busyError: 'Service occupé.',
    invalidError: 'Dimensions ou coefficients matriciels invalides.',
  },
  ar: {
    tag: 'الجبر الخطي · حساب نسبي دقيق (حتى 8×8)',
    title: 'الجبر الخطي الجامعي',
    opLabel: 'العملية',
    rowsLabel: 'الصفوف',
    colsLabel: 'الأعمدة',
    scalarLabel: 'العدد الثابت k',
    fieldLabel: 'الحقل',
    fieldReal: 'حقيقي (ℝ)',
    fieldComplex: 'عقدي (ℂ)',
    verifyToggle: 'التحقق من إجابتي (مع تلميحات من 3 مستويات)',
    hintLevel: 'تفصيل التلميح',
    level1: 'مفاهيمي',
    level2: 'قاعدة',
    level3: 'خطوة مفصلة',
    matrixA: 'المصفوفة A',
    matrixB: 'المصفوفة B',
    vectorB: 'الطرف الأيمن B',
    proposedMatrix: 'المصفوفة المقترحة',
    proposedScalar: 'القيمة المقترحة',
    proposedSystem: 'الحل المقترح X (مفصول بفاصلة، مثل 1 - 2*t_1, t_1 أو inconsistent)',
    run: 'احسب بدقة',
    verifyBtn: 'تحقق من إجابتي',
    revealSolution: 'إظهار الحل عند الطلب',
    running: 'جارٍ الحساب…',
    pasteHint: 'يدعم الكسور (1/2) ولصق المصفوفات.',
    demoDet: 'محدد [[2,1],[3,4]]',
    demoInvWrong: 'معكوس (إجابة خاطئة)',
    demoSingular: 'شاذة [[1,2],[2,4]]',
    demoSysUnique: 'نظام: حل وحيد',
    demoSysIncomp: 'نظام: غير متسق',
    demoSysInf: 'نظام: لانهاية حلول',
    demoEigen: 'القيم الذاتية (≤4×4)',
    demoNonDiag: 'غير قابلة للتقطير',
    verified: 'تم التحقق الرمزي',
    revisit: 'راجع هذه الخطوة',
    hint: 'تلميح دون كشف الإجابة',
    stepsTitle: 'خطوات غاوس / غاوس-جوردان',
    expectedTitle: 'النتيجة الرمزية المتوقعة',
    charPoly: 'كثير الحدود المميز',
    diagonalizable: 'قابلة للتقطير',
    yes: 'نعم',
    no: 'لا',
    ranks: 'الرتب',
    freeVars: 'المتغيرات الحرة',
    parametric: 'الحل البارامتري',
    noSolution: 'نظام غير متسق (لا يوجد حل).',
    limits: 'محدود بمصفوفات 8×8 كحد أقصى (القيم الذاتية ≤ 4×4) مع حساب كسري دقيق عبر SymPy.',
    ops: {
      determinant: 'المحدد',
      inverse: 'المعكوس (A⁻¹)',
      rank: 'الرتبة',
      transpose: 'المنقول (Aᵀ)',
      ref: 'الشكل المدرج (REF)',
      rref: 'غاوس-جوردان (RREF)',
      add: 'الجمع (A + B)',
      subtract: 'الطرح (A − B)',
      multiply: 'الضرب (A × B)',
      scalar_multiply: 'الضرب بعدد (k · A)',
      solve: 'نظام خطي (AX = B)',
      eigen: 'القيم الذاتية وقابلية التقطير',
    },
    networkError: 'الخدمة غير متاحة.',
    timeoutError: 'انتهت مهلة الحساب.',
    busyError: 'الخدمة مشغولة.',
    invalidError: 'أبعاد أو قيم المصفوفة غير صالحة.',
  },
} as const;

export function LinearAlgebraWorkspace({ language }: { language: Language }) {
  const t = L_COPY[language];
  const [op, setOp] = useState<LinearOp>('determinant');
  const [matA, setMatA] = useState<MatrixGrid>([
    ['2', '1'],
    ['3', '4'],
  ]);
  const [matB, setMatB] = useState<MatrixGrid>([
    ['1', '0'],
    ['0', '1'],
  ]);
  const [vecB, setVecB] = useState<string[]>(['5', '11']);
  const [scalar, setScalar] = useState('1/2');
  const [field, setField] = useState<'real' | 'complex'>('real');
  const [verifyMode, setVerifyMode] = useState(true);
  const [hintLevel, setHintLevel] = useState(1);
  const [proposedMat, setProposedMat] = useState<MatrixGrid>([
    ['4/5', '-1/5'],
    ['-3/5', '2/5'],
  ]);
  const [proposedScalar, setProposedScalar] = useState('5');
  const [proposedSystem, setProposedSystem] = useState('1, 3');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [output, setOutput] = useState<Record<string, unknown> | null>(null);

  const canVerify = VERIFIABLE_OPS.has(op);
  const isVerifyActive = canVerify && verifyMode;

  function handleResizeA(r: number, c: number) {
    setMatA((prev) => resizeMatrixGrid(prev, r, c));
    if (op === 'add' || op === 'subtract') {
      setMatB((prev) => resizeMatrixGrid(prev, r, c));
      setProposedMat((prev) => resizeMatrixGrid(prev, r, c));
    } else if (op === 'transpose') {
      setProposedMat((prev) => resizeMatrixGrid(prev, c, r));
    } else if (op === 'multiply') {
      setMatB((prev) => resizeMatrixGrid(prev, c, prev[0]?.length ?? 2));
      setProposedMat((prev) => resizeMatrixGrid(prev, r, matB[0]?.length ?? 2));
    } else {
      setProposedMat((prev) => resizeMatrixGrid(prev, r, c));
    }
    setVecB((prev) => Array.from({ length: r }, (_, i) => prev[i] ?? '0'));
    setOutput(null);
  }

  function handleResizeB(r: number, c: number) {
    setMatB((prev) => resizeMatrixGrid(prev, r, c));
    if (op === 'multiply') {
      setProposedMat((prev) => resizeMatrixGrid(prev, matA.length, c));
    }
    setOutput(null);
  }

  function loadDemo(
    kind:
      | 'det'
      | 'invWrong'
      | 'singular'
      | 'sysUnique'
      | 'sysIncomp'
      | 'sysInf'
      | 'eigen'
      | 'nonDiag'
  ) {
    setError('');
    setOutput(null);
    if (kind === 'det') {
      setOp('determinant');
      setVerifyMode(true);
      setMatA([
        ['2', '1'],
        ['3', '4'],
      ]);
      setProposedScalar('5');
    } else if (kind === 'invWrong') {
      setOp('inverse');
      setVerifyMode(true);
      setMatA([
        ['2', '1'],
        ['3', '4'],
      ]);
      setProposedMat([
        ['4', '-1'],
        ['-3', '2'],
      ]);
    } else if (kind === 'singular') {
      setOp('inverse');
      setVerifyMode(false);
      setMatA([
        ['1', '2'],
        ['2', '4'],
      ]);
    } else if (kind === 'sysUnique') {
      setOp('solve');
      setVerifyMode(true);
      setMatA([
        ['2', '1'],
        ['3', '4'],
      ]);
      setVecB(['5', '11']);
      setProposedSystem('9/5, 7/5');
    } else if (kind === 'sysIncomp') {
      setOp('solve');
      setVerifyMode(true);
      setMatA([
        ['1', '2'],
        ['2', '4'],
      ]);
      setVecB(['3', '5']);
      setProposedSystem('inconsistent');
    } else if (kind === 'sysInf') {
      setOp('solve');
      setVerifyMode(true);
      setMatA([
        ['1', '2'],
        ['2', '4'],
      ]);
      setVecB(['3', '6']);
      setProposedSystem('3 - 2*s, s');
    } else if (kind === 'eigen') {
      setOp('eigen');
      setVerifyMode(false);
      setField('real');
      setMatA([
        ['4', '1'],
        ['2', '3'],
      ]);
    } else {
      setOp('eigen');
      setVerifyMode(false);
      setField('real');
      setMatA([
        ['1', '1'],
        ['0', '1'],
      ]);
    }
  }

  async function submitAction(revealAnswer = false) {
    setLoading(true);
    setError('');
    if (!revealAnswer) setOutput(null);
    try {
      let url = '/api/linear/matrix';
      let body: Record<string, unknown> = {
        rows: matA,
        operation: op,
        other: op === 'add' || op === 'subtract' || op === 'multiply' ? matB : null,
        scalar: op === 'scalar_multiply' ? scalar : null,
        field,
      };

      if (op === 'solve') {
        url = '/api/linear/solve';
        if (isVerifyActive) {
          const norm = proposedSystem.trim().toLowerCase();
          const parsedProp =
            norm === 'inconsistent' || norm === 'none' || norm === 'incompatible'
              ? norm
              : proposedSystem
                  .split(',')
                  .map((s) => s.trim())
                  .filter(Boolean);
          body = {
            coefficients: matA,
            values: vecB,
            proposed: parsedProp,
            language,
            hint_level: hintLevel,
            reveal_answer: revealAnswer,
          };
        } else {
          body = { coefficients: matA, values: vecB };
        }
      } else if (isVerifyActive) {
        url = '/api/linear/verify-matrix';
        body = {
          rows: matA,
          operation: op,
          proposed: op === 'determinant' || op === 'rank' ? proposedScalar : proposedMat,
          other: op === 'add' || op === 'subtract' || op === 'multiply' ? matB : null,
          scalar: op === 'scalar_multiply' ? scalar : null,
          language,
          hint_level: hintLevel,
          reveal_answer: revealAnswer,
        };
      }

      const data = (await requestJson(
        url,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        },
        t
      )) as Record<string, unknown>;
      setOutput(data);
    } catch (err) {
      setError(
        err instanceof TypeError ? t.networkError : err instanceof Error ? err.message : t.networkError
      );
    } finally {
      setLoading(false);
    }
  }

  const hasResult = output !== null;
  const isVerificationResult = hasResult && 'verdict' in output;
  const isVerified = isVerificationResult && output.verified === true;

  return (
    <section id="workspace" className="workspace" aria-label={t.title}>
      <div className="workspace-top">
        <div>
          <span className="tag">{t.tag}</span>
          <h2>{t.title}</h2>
        </div>
        <span className="step-count" dir="ltr">
          {matA.length}×{matA[0]?.length ?? 1} <span>/ 8×8</span>
        </span>
      </div>

      <div className="demo-bar">
        <button type="button" className="demo-pill" onClick={() => loadDemo('det')}>
          {t.demoDet}
        </button>
        <button type="button" className="demo-pill warn" onClick={() => loadDemo('invWrong')}>
          {t.demoInvWrong}
        </button>
        <button type="button" className="demo-pill warn" onClick={() => loadDemo('singular')}>
          {t.demoSingular}
        </button>
        <button type="button" className="demo-pill" onClick={() => loadDemo('sysUnique')}>
          {t.demoSysUnique}
        </button>
        <button type="button" className="demo-pill warn" onClick={() => loadDemo('sysIncomp')}>
          {t.demoSysIncomp}
        </button>
        <button type="button" className="demo-pill" onClick={() => loadDemo('sysInf')}>
          {t.demoSysInf}
        </button>
        <button type="button" className="demo-pill" onClick={() => loadDemo('eigen')}>
          {t.demoEigen}
        </button>
        <button type="button" className="demo-pill warn" onClick={() => loadDemo('nonDiag')}>
          {t.demoNonDiag}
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
            {t.opLabel}
            <select
              aria-label={t.opLabel}
              value={op}
              onChange={(e) => {
                setOp(e.target.value as LinearOp);
                setOutput(null);
              }}
            >
              {(Object.keys(t.ops) as LinearOp[]).map((key) => (
                <option key={key} value={key}>
                  {t.ops[key]}
                </option>
              ))}
            </select>
          </label>
          {op === 'scalar_multiply' && (
            <label>
              {t.scalarLabel}
              <input dir="ltr" value={scalar} onChange={(e) => setScalar(e.target.value)} required />
            </label>
          )}
          {op === 'eigen' && (
            <label>
              {t.fieldLabel}
              <select
                value={field}
                onChange={(e) => setField(e.target.value as 'real' | 'complex')}
              >
                <option value="real">{t.fieldReal}</option>
                <option value="complex">{t.fieldComplex}</option>
              </select>
            </label>
          )}
        </div>

        {canVerify && (
          <div className="history-setting" style={{ marginBottom: 12 }}>
            <label>
              <input
                type="checkbox"
                checked={verifyMode}
                onChange={(e) => {
                  setVerifyMode(e.target.checked);
                  setOutput(null);
                }}
              />
              {t.verifyToggle}
            </label>
          </div>
        )}

        <div className="matrix-editors">
          <MatrixEditor
            label={t.matrixA}
            grid={matA}
            onChange={setMatA}
            allowResize
            onResize={handleResizeA}
            rowsLabel={t.rowsLabel}
            colsLabel={t.colsLabel}
            pasteHint={t.pasteHint}
          />

          {(op === 'add' || op === 'subtract' || op === 'multiply') && (
            <MatrixEditor
              label={t.matrixB}
              grid={matB}
              onChange={setMatB}
              allowResize={op === 'multiply'}
              onResize={handleResizeB}
              rowsLabel={t.rowsLabel}
              colsLabel={t.colsLabel}
            />
          )}

          {op === 'solve' && (
            <div className="matrix-block">
              <span className="matrix-label">{t.vectorB}</span>
              <div className="matrix-scroll" dir="ltr">
                <div className="matrix-grid" style={{ gridTemplateColumns: 'minmax(64px, 84px)' }}>
                  {vecB.map((val, i) => (
                    <input
                      key={i}
                      type="text"
                      dir="ltr"
                      aria-label={`B[${i + 1}]`}
                      value={val}
                      onChange={(e) => {
                        const v = e.target.value;
                        setVecB((prev) => prev.map((cur, idx) => (idx === i ? v : cur)));
                      }}
                    />
                  ))}
                </div>
              </div>
            </div>
          )}

          {isVerifyActive &&
            (op === 'determinant' || op === 'rank' ? (
              <div className="param-grid">
                <label className="expr-field">
                  {t.proposedScalar}
                  <input
                    dir="ltr"
                    id="linear-proposed-scalar"
                    value={proposedScalar}
                    onChange={(e) => setProposedScalar(e.target.value)}
                    required
                  />
                </label>
              </div>
            ) : op === 'solve' ? (
              <div className="param-grid">
                <label className="expr-field">
                  {t.proposedSystem}
                  <input
                    dir="ltr"
                    id="linear-proposed-system"
                    value={proposedSystem}
                    onChange={(e) => setProposedSystem(e.target.value)}
                    required
                  />
                </label>
              </div>
            ) : (
              <MatrixEditor
                label={t.proposedMatrix}
                grid={proposedMat}
                onChange={setProposedMat}
                allowResize
                onResize={(r, c) => setProposedMat((prev) => resizeMatrixGrid(prev, r, c))}
                rowsLabel={t.rowsLabel}
                colsLabel={t.colsLabel}
              />
            ))}
        </div>

        {isVerifyActive && (
          <div className="hint-level">
            <label htmlFor="linear-hint-level">{t.hintLevel}</label>
            <select
              id="linear-hint-level"
              value={hintLevel}
              onChange={(e) => setHintLevel(Number(e.target.value))}
            >
              <option value={1}>{t.level1}</option>
              <option value={2}>{t.level2}</option>
              <option value={3}>{t.level3}</option>
            </select>
          </div>
        )}

        <button className="primary-button" type="submit" disabled={loading}>
          {loading ? t.running : isVerifyActive ? t.verifyBtn : t.run}
          <span aria-hidden="true">↗</span>
        </button>
      </form>

      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}

      {output && (
        <section
          className={`result ${
            isVerificationResult ? (isVerified ? 'correct' : 'incorrect') : 'correct'
          }`}
          aria-live="polite"
        >
          {isVerificationResult && (
            <>
              <div className="result-title">
                <span className="result-icon">{isVerified ? '✓' : '↗'}</span>
                <div>
                  <span className="result-label">{isVerified ? t.verified : t.revisit}</span>
                  <h3>{String(output.explanation)}</h3>
                </div>
              </div>
              {!isVerified && typeof output.hint === 'string' && (
                <div className="hint">
                  <span className="hint-bulb">✳</span>
                  <div>
                    <b>{t.hint}</b>
                    <p>{output.hint}</p>
                  </div>
                </div>
              )}
              {!isVerified && output.expected === null && (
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
              {output.expected !== null && output.expected !== undefined && (
                <div className="calculation revealed-box">
                  <span>{t.expectedTitle}</span>
                  {Array.isArray(output.expected) ? (
                    Array.isArray(output.expected[0]) ? (
                      <KatexMatrix rows={output.expected as string[][]} />
                    ) : (
                      <KatexMatrix rows={(output.expected as string[]).map((v) => [v])} />
                    )
                  ) : (
                    <KatexExpr expr={String(output.expected)} />
                  )}
                </div>
              )}
            </>
          )}

          {!isVerificationResult && op === 'eigen' && (
            <div>
              <div className="calculation">
                <span>{t.charPoly}</span>
                <KatexExpr expr={String(output.characteristic_polynomial ?? '')} />
                <span>
                  · {t.diagonalizable}:{' '}
                  <strong>{output.diagonalizable ? t.yes : t.no}</strong> (
                  {String(output.field ?? 'real')})
                </span>
              </div>
              <div className="cp-list" style={{ marginTop: 10 }}>
                {Array.isArray(output.result) &&
                  (output.result as EigenPair[]).map((ep, idx) => (
                    <div key={idx} className="cp-chip">
                      λ = <KatexExpr expr={ep.eigenvalue} /> (alg={ep.algebraic_multiplicity},
                      geom={ep.geometric_multiplicity}) →{' '}
                      {ep.eigenvectors.map((vec, vi) => (
                        <KatexMatrix key={vi} rows={vec.map((c) => [c])} />
                      ))}
                    </div>
                  ))}
              </div>
            </div>
          )}

          {!isVerificationResult && op === 'solve' && (
            <div>
              <div className="calculation">
                <span>
                  {t.ranks}: rank(A)={String(output.rank_a)}, rank([A|B])=
                  {String(output.rank_augmented)}
                </span>
                {Array.isArray(output.solution) ? (
                  <KatexMatrix rows={(output.solution as string[]).map((v) => [v])} />
                ) : (
                  <span>{t.noSolution}</span>
                )}
              </div>
              {Array.isArray(output.free_variables) && output.free_variables.length > 0 && (
                <div className="calculation" style={{ marginTop: 8 }}>
                  <span>{t.freeVars}:</span>
                  <code dir="ltr">{(output.free_variables as string[]).join(', ')}</code>
                </div>
              )}
            </div>
          )}

          {!isVerificationResult && op !== 'eigen' && op !== 'solve' && (
            <div className="calculation">
              {Array.isArray(output.result) ? (
                <KatexMatrix rows={output.result as string[][]} />
              ) : (
                <KatexExpr expr={String(output.result)} />
              )}
            </div>
          )}

          {Array.isArray(output.steps) && output.steps.length > 0 && (
            <details style={{ marginTop: 12 }}>
              <summary>{t.stepsTitle}</summary>
              <div className="cp-list" style={{ marginTop: 8, flexDirection: 'column' }}>
                {(output.steps as GaussStep[]).map((st, idx) => (
                  <div key={idx} className="cp-chip" dir="ltr">
                    <code>{st.op}</code> → <KatexMatrix rows={st.matrix} />
                  </div>
                ))}
              </div>
            </details>
          )}
        </section>
      )}

      <div className="privacy-note">
        <span>◈</span> {t.limits}
      </div>
    </section>
  );
}
