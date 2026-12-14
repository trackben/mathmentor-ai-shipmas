import React, { useEffect, useState } from 'react';
import { requestJson } from '../api-response.js';
import type { Language } from '../calculus-data.js';
import { MatrixEditor, MatrixGrid } from './MatrixEditor.js';

interface PracticeExercise {
  id: string;
  family_id: string;
  discipline: string;
  skill: string;
  difficulty: string;
  statement: string;
  expression: string;
  answer_format: 'expression' | 'scalar' | 'matrix' | 'system' | 'parity';
  points: number;
  hints: [string, string, string];
  correction_method: string;
}

interface VerifyResponse {
  exercise_id: string;
  verdict: string;
  verified: boolean;
  expected: string | null;
  solution: string | null;
  hint: string | null;
}

const P_COPY = {
  en: {
    tag: 'PRACTICE CENTER · 32 FAMILIES',
    title: 'Practice Center',
    discipline: 'Discipline',
    allDisc: 'All disciplines',
    skill: 'Chapter / Skill',
    allSkills: 'All skills',
    difficulty: 'Difficulty',
    allDiff: 'All levels',
    beginner: 'Beginner',
    intermediate: 'Intermediate',
    advanced: 'Advanced',
    generate: 'New exercise',
    similar: 'Similar exercise',
    retry: 'Retry',
    answerLabel: 'Your answer',
    hintLevel: 'Hint detail',
    level1: 'Conceptual',
    level2: 'Rule',
    level3: 'Worked step',
    check: 'Check answer',
    checking: 'Checking…',
    reveal: 'Reveal solution',
    verified: 'SYMBOLICALLY VERIFIED',
    revisit: 'REVIEW THIS STEP',
    hint: 'A hint, without the answer',
    solution: 'Reference solution',
    progress: 'Session progress',
    solved: 'solved',
    attempts: 'attempts',
    disciplines: {
      calculus: 'Calculus',
      linear_algebra: 'Linear algebra',
      fourier: 'Fourier',
      ode: 'ODEs',
    },
    networkError: 'Service unavailable. Your answer is preserved.',
    timeoutError: 'Computation timed out.',
    busyError: 'Service busy; please retry.',
    invalidError: 'Please check your mathematical syntax.',
  },
  fr: {
    tag: 'CENTRE D’ENTRAÎNEMENT · 32 FAMILLES',
    title: 'Practice Center',
    discipline: 'Discipline',
    allDisc: 'Toutes disciplines',
    skill: 'Chapitre / Compétence',
    allSkills: 'Toutes compétences',
    difficulty: 'Difficulté',
    allDiff: 'Tous niveaux',
    beginner: 'Débutant',
    intermediate: 'Intermédiaire',
    advanced: 'Avancé',
    generate: 'Nouvel exercice',
    similar: 'Exercice similaire',
    retry: 'Nouvelle tentative',
    answerLabel: 'Votre réponse',
    hintLevel: 'Détail de l’indice',
    level1: 'Concept',
    level2: 'Règle',
    level3: 'Étape détaillée',
    check: 'Vérifier',
    checking: 'Vérification…',
    reveal: 'Afficher la solution',
    verified: 'VÉRIFIÉ SYMBOLIQUEMENT',
    revisit: 'ÉTAPE À REVOIR',
    hint: 'Un indice, sans la réponse',
    solution: 'Solution de référence',
    progress: 'Progression de la session',
    solved: 'réussis',
    attempts: 'tentatives',
    disciplines: {
      calculus: 'Analyse',
      linear_algebra: 'Algèbre linéaire',
      fourier: 'Fourier',
      ode: 'EDO',
    },
    networkError: 'Service indisponible. Votre réponse est conservée.',
    timeoutError: 'Calcul expiré.',
    busyError: 'Service occupé ; réessayez.',
    invalidError: 'Veuillez vérifier votre syntaxe mathématique.',
  },
  ar: {
    tag: 'مركز التدريب · 32 عائلة تمارين',
    title: 'Practice Center',
    discipline: 'التخصص',
    allDisc: 'كل التخصصات',
    skill: 'الفصل / المهارة',
    allSkills: 'كل المهارات',
    difficulty: 'المستوى',
    allDiff: 'كل المستويات',
    beginner: 'مبتدئ',
    intermediate: 'متوسط',
    advanced: 'متقدم',
    generate: 'تمرين جديد',
    similar: 'تمرين مشابه',
    retry: 'محاولة جديدة',
    answerLabel: 'إجابتك',
    hintLevel: 'تفصيل التلميح',
    level1: 'مفاهيمي',
    level2: 'قاعدة',
    level3: 'خطوة مفصلة',
    check: 'تحقق من الإجابة',
    checking: 'جارٍ التحقق…',
    reveal: 'إظهار الحل عند الطلب',
    verified: 'تم التحقق الرمزي',
    revisit: 'راجع هذه الخطوة',
    hint: 'تلميح دون كشف الإجابة',
    solution: 'الحل المرجعي',
    progress: 'تقدم الجلسة',
    solved: 'صحيحة',
    attempts: 'محاولات',
    disciplines: {
      calculus: 'التحليل الرياضي',
      linear_algebra: 'الجبر الخطي',
      fourier: 'فورييه',
      ode: 'المعادلات التفاضلية',
    },
    networkError: 'الخدمة غير متاحة. تم حفظ إجابتك.',
    timeoutError: 'انتهت مهلة الحساب.',
    busyError: 'الخدمة مشغولة؛ أعد المحاولة.',
    invalidError: 'يرجى التحقق من الصيغة الرياضية.',
  },
} as const;

export function PracticeWorkspace({
  language,
  initialSkill,
}: {
  language: Language;
  initialSkill?: string | null;
}) {
  const t = P_COPY[language];
  const [discipline, setDiscipline] = useState<string>('');
  const [skill, setSkill] = useState<string>(initialSkill ?? '');
  const [difficulty, setDifficulty] = useState<string>('');
  const [skillsByDisc, setSkillsByDisc] = useState<Record<string, string[]>>({});
  const [exercise, setExercise] = useState<PracticeExercise | null>(null);
  const [proposed, setProposed] = useState('');
  const [matGrid, setMatGrid] = useState<MatrixGrid>([
    ['0', '0'],
    ['0', '0'],
  ]);
  const [hintLevel, setHintLevel] = useState(1);
  const [result, setResult] = useState<VerifyResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [stats, setStats] = useState({ solved: 0, attempts: 0 });

  useEffect(() => {
    void fetch('/api/practice/catalog')
      .then((r) => r.json())
      .then((data: { skills?: Record<string, string[]> }) => {
        if (data.skills) setSkillsByDisc(data.skills);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (initialSkill) setSkill(initialSkill);
    void loadExercise(false, initialSkill ?? undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialSkill]);

  async function loadExercise(similar = false, overrideSkill?: string) {
    setLoading(true);
    setError('');
    setResult(null);
    try {
      const data = (await requestJson(
        '/api/practice/generate',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            discipline: discipline || null,
            skill: (overrideSkill ?? (similar && exercise ? exercise.skill : skill)) || null,
            difficulty: difficulty || null,
            count: 1,
            exclude_ids: exercise ? [exercise.id] : [],
          }),
        },
        t
      )) as { exercises: PracticeExercise[] };
      if (data.exercises.length) {
        const nextEx = data.exercises[0];
        setExercise(nextEx);
        setProposed('');
        setMatGrid([
          ['0', '0'],
          ['0', '0'],
        ]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : t.networkError);
    } finally {
      setLoading(false);
    }
  }

  async function verify(revealAnswer = false) {
    if (!exercise) return;
    setLoading(true);
    setError('');
    try {
      const payloadProposed =
        exercise.answer_format === 'matrix' ? matGrid : proposed;
      const res = (await requestJson(
        '/api/practice/verify',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            exercise_id: exercise.id,
            proposed: payloadProposed,
            language,
            hint_level: hintLevel,
            reveal_answer: revealAnswer,
          }),
        },
        t
      )) as VerifyResponse;
      setResult(res);
      if (!revealAnswer) {
        setStats((s) => ({
          solved: s.solved + (res.verified ? 1 : 0),
          attempts: s.attempts + 1,
        }));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : t.networkError);
    } finally {
      setLoading(false);
    }
  }

  const availableSkills = discipline
    ? skillsByDisc[discipline] ?? []
    : Object.values(skillsByDisc).flat();

  return (
    <section id="workspace" className="workspace" aria-label={t.title}>
      <div className="workspace-top">
        <div>
          <span className="tag">{t.tag}</span>
          <h2>{t.title}</h2>
        </div>
        <span className="step-count">
          {t.progress}: {stats.solved}/{stats.attempts} {t.solved}
        </span>
      </div>

      <div className="param-grid">
        <label>
          {t.discipline}
          <select
            aria-label={t.discipline}
            value={discipline}
            onChange={(e) => {
              setDiscipline(e.target.value);
              setSkill('');
            }}
          >
            <option value="">{t.allDisc}</option>
            <option value="calculus">{t.disciplines.calculus}</option>
            <option value="linear_algebra">{t.disciplines.linear_algebra}</option>
            <option value="fourier">{t.disciplines.fourier}</option>
            <option value="ode">{t.disciplines.ode}</option>
          </select>
        </label>
        <label>
          {t.skill}
          <select aria-label={t.skill} value={skill} onChange={(e) => setSkill(e.target.value)}>
            <option value="">{t.allSkills}</option>
            {availableSkills.map((sk) => (
              <option key={sk} value={sk}>
                {sk}
              </option>
            ))}
          </select>
        </label>
        <label>
          {t.difficulty}
          <select aria-label={t.difficulty} value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            <option value="">{t.allDiff}</option>
            <option value="beginner">{t.beginner}</option>
            <option value="intermediate">{t.intermediate}</option>
            <option value="advanced">{t.advanced}</option>
          </select>
        </label>
      </div>

      <div className="demo-bar">
        <button type="button" className="secondary-button" disabled={loading} onClick={() => void loadExercise(false)}>
          {t.generate}
        </button>
        {exercise && (
          <button type="button" className="demo-pill" disabled={loading} onClick={() => void loadExercise(true)}>
            {t.similar}
          </button>
        )}
        {result && !result.verified && (
          <button
            type="button"
            className="demo-pill warn"
            onClick={() => {
              setResult(null);
              setProposed('');
            }}
          >
            {t.retry}
          </button>
        )}
      </div>

      {exercise && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void verify(false);
          }}
        >
          <div className="prompt">
            <div className="prompt-label" dir="ltr">
              {exercise.id} · {exercise.discipline} · {exercise.skill} ({exercise.difficulty})
            </div>
            <div className="prompt-text">{exercise.statement}</div>
          </div>

          {exercise.answer_format === 'matrix' ? (
            <MatrixEditor label={t.answerLabel} grid={matGrid} onChange={setMatGrid} />
          ) : (
            <div className="param-grid">
              <label className="expr-field">
                {t.answerLabel}
                <input
                  dir="ltr"
                  id="practice-answer"
                  value={proposed}
                  onChange={(e) => setProposed(e.target.value)}
                  required
                />
              </label>
            </div>
          )}

          <div className="hint-level">
            <label htmlFor="practice-hint">{t.hintLevel}</label>
            <select
              id="practice-hint"
              value={hintLevel}
              onChange={(e) => setHintLevel(Number(e.target.value))}
            >
              <option value={1}>{t.level1}</option>
              <option value={2}>{t.level2}</option>
              <option value={3}>{t.level3}</option>
            </select>
          </div>

          <button className="primary-button" type="submit" disabled={loading}>
            {loading ? t.checking : t.check} ↗
          </button>
        </form>
      )}

      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}

      {result && (
        <section className={`result ${result.verified ? 'correct' : 'incorrect'}`} aria-live="polite">
          <div className="result-title">
            <span className="result-icon">{result.verified ? '✓' : '↗'}</span>
            <div>
              <span className="result-label">{result.verified ? t.verified : t.revisit}</span>
              <h3>{result.verified ? t.verified : result.verdict}</h3>
            </div>
          </div>
          {!result.verified && result.hint && (
            <div className="hint">
              <span className="hint-bulb">✳</span>
              <div>
                <b>{t.hint}</b>
                <p>{result.hint}</p>
              </div>
            </div>
          )}
          {!result.verified && result.expected === null && (
            <div className="reveal-row">
              <span />
              <button type="button" className="secondary-button" onClick={() => void verify(true)}>
                {t.reveal}
              </button>
            </div>
          )}
          {result.expected && (
            <div className="calculation revealed-box" dir="ltr">
              <span>{t.solution}:</span>
              <code>{result.expected}</code>
            </div>
          )}
        </section>
      )}
    </section>
  );
}
