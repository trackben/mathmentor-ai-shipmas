import React, { useEffect, useState } from 'react';
import { requestJson } from '../api-response.js';
import type { Language } from '../calculus-data.js';

interface ExamQuestion {
  id: string;
  discipline: string;
  skill: string;
  difficulty: string;
  statement: string;
  answer_format: string;
  points: number;
}

interface ExamSessionStart {
  session_id: string;
  seed: number;
  count: number;
  duration_seconds: number | null;
  expires_at: number | null;
  questions: ExamQuestion[];
}

interface ExamReportItem {
  id: string;
  discipline: string;
  skill: string;
  statement: string;
  submitted: string | null;
  status: 'correct' | 'incorrect' | 'unanswered' | 'inconclusive' | 'evaluation_error';
  points_earned: number;
  points_possible: number;
  expected_answer: string;
  solution: string;
}

interface ExamReport {
  session_id: string;
  provisional: boolean;
  timed_out: boolean;
  elapsed_seconds: number;
  score_on_20: number;
  earned_points: number;
  total_points: number;
  counts: Record<string, number>;
  by_discipline: Record<string, { correct: number; total: number }>;
  by_skill: Record<string, { discipline: string; correct: number; total: number }>;
  weak_skills: string[];
  insufficient_sample_skills: string[];
  items: ExamReportItem[];
}

interface LocalExamRecord {
  date: string;
  score: number;
  elapsed: number;
  count: number;
}

const HISTORY_KEY = 'mathmentor-exam-history-v1';

const EC_COPY = {
  en: {
    tag: 'EXAM CENTER · SELF-ASSESSMENT (/20)',
    title: 'Exam Center',
    disclaimer:
      'Formative self-assessment tool (not an anti-cheat proctored exam). No hints or answers are exposed before submission.',
    discipline: 'Scope',
    multi: 'Multidisciplinary (all 4)',
    count: 'Questions',
    difficulty: 'Difficulty',
    allDiff: 'Mixed levels',
    duration: 'Duration',
    unlimited: 'Unlimited',
    min10: '10 min',
    min20: '20 min',
    min30: '30 min',
    seedLabel: 'Optional seed (blank = random)',
    start: 'Start exam',
    prev: 'Previous',
    next: 'Next',
    flag: 'Flag for review',
    unflag: 'Unflag',
    submit: 'Submit & grade (/20)',
    retrySubmit: 'Resume grading (answers preserved)',
    grading: 'Grading…',
    restart: 'Configure new exam',
    scoreLabel: 'Score',
    provisionalBadge: 'Provisional (some items inconclusive/error)',
    timedOutBadge: 'Time limit reached',
    timeUsed: 'Time used',
    weakTitle: 'Recommended skills to practice',
    insufficientNote: 'Insufficient sample (< 2 items) to estimate mastery for:',
    practiceSkill: 'Practice',
    answerPlaceholder: 'Enter answer (for 2×2 matrix use [[a,b],[c,d]])',
    consentLabel: 'Save exam scores locally on this device (explicit consent; zero external transfer)',
    clearHistory: 'Clear local history',
    historyTitle: 'Local exam history',
    networkError: 'Network or server error while grading. Your answers are preserved.',
    timeoutError: 'Server grading timed out. Click Resume grading.',
    busyError: 'Server busy. Click Resume grading.',
    invalidError: 'Invalid request.',
  },
  fr: {
    tag: 'CENTRE D’EXAMEN · AUTO-ÉVALUATION (/20)',
    title: 'Exam Center',
    disclaimer:
      'Outil de préparation et d’auto-évaluation formative (sans système anti-triche). Aucun indice ni solution avant soumission.',
    discipline: 'Périmètre',
    multi: 'Pluridisciplinaire (4 matières)',
    count: 'Questions',
    difficulty: 'Difficulté',
    allDiff: 'Niveaux mixtes',
    duration: 'Durée',
    unlimited: 'Illimitée',
    min10: '10 min',
    min20: '20 min',
    min30: '30 min',
    seedLabel: 'Seed optionnelle (vide = aléatoire)',
    start: 'Démarrer l’examen',
    prev: 'Précédent',
    next: 'Suivant',
    flag: 'Marquer à revoir',
    unflag: 'Retirer marque',
    submit: 'Soumettre et noter (/20)',
    retrySubmit: 'Reprendre la correction (réponses conservées)',
    grading: 'Correction…',
    restart: 'Nouvel examen',
    scoreLabel: 'Note',
    provisionalBadge: 'Résultat provisoire (questions indéterminées / erreur)',
    timedOutBadge: 'Temps écoulé',
    timeUsed: 'Temps utilisé',
    weakTitle: 'Compétences à retravailler',
    insufficientNote: 'Échantillon insuffisant (< 2 questions) pour estimer la maîtrise :',
    practiceSkill: 'S’entraîner',
    answerPlaceholder: 'Votre réponse (pour matrice 2×2 : [[a,b],[c,d]])',
    consentLabel:
      'Enregistrer mes notes localement sur cet appareil (consentement explicite ; aucun transfert tiers)',
    clearHistory: 'Supprimer l’historique',
    historyTitle: 'Historique local des examens',
    networkError: 'Erreur réseau/serveur pendant la correction. Vos réponses sont conservées.',
    timeoutError: 'Délai dépassé. Cliquez sur Reprendre la correction.',
    busyError: 'Serveur occupé. Cliquez sur Reprendre la correction.',
    invalidError: 'Requête invalide.',
  },
  ar: {
    tag: 'مركز الامتحان · تقييم ذاتي (/20)',
    title: 'Exam Center',
    disclaimer:
      'أداة تحضير وتقييم ذاتي (وليست نظام مراقبة رسمي). لا تُعرض أي تلميحات أو حلول قبل التسليم.',
    discipline: 'المجال',
    multi: 'متعدد التخصصات (4 مواد)',
    count: 'الأسئلة',
    difficulty: 'المستوى',
    allDiff: 'مستويات مختلطة',
    duration: 'المدة',
    unlimited: 'غير محدودة',
    min10: '10 دقائق',
    min20: '20 دقيقة',
    min30: '30 دقيقة',
    seedLabel: 'بذرة اختيارية (فارغ = عشوائي)',
    start: 'بدء الامتحان',
    prev: 'السابق',
    next: 'التالي',
    flag: 'وضع علامة للمراجعة',
    unflag: 'إزالة العلامة',
    submit: 'تسليم وتصحيح (/20)',
    retrySubmit: 'استئناف التصحيح (الإجابات محفوظة)',
    grading: 'جارٍ التصحيح…',
    restart: 'امتحان جديد',
    scoreLabel: 'النتيجة',
    provisionalBadge: 'نتيجة مؤقتة (بعض الأسئلة غير محسومة)',
    timedOutBadge: 'انتهى الوقت',
    timeUsed: 'الوقت المستغرق',
    weakTitle: 'مهارات يُنصح بمراجعتها',
    insufficientNote: 'عينة غير كافية (< سؤالين) لتقدير الإتقان في:',
    practiceSkill: 'تدرّب',
    answerPlaceholder: 'أدخل الإجابة (للمصفوفة [[a,b],[c,d]])',
    consentLabel: 'حفظ النتائج محلياً على هذا الجهاز (موافقة صريحة؛ دون أي نقل خارجي)',
    clearHistory: 'مسح السجل المحلي',
    historyTitle: 'سجل الامتحانات المحلي',
    networkError: 'خطأ في الشبكة/الخادم أثناء التصحيح. تم الاحتفاظ بإجاباتك.',
    timeoutError: 'انتهت المهلة. اضغط استئناف التصحيح.',
    busyError: 'الخادم مشغول. اضغط استئناف التصحيح.',
    invalidError: 'طلب غير صالح.',
  },
} as const;

export function ExamCenterWorkspace({
  language,
  onPracticeSkill,
}: {
  language: Language;
  onPracticeSkill: (skill: string) => void;
}) {
  const t = EC_COPY[language];
  const [discipline, setDiscipline] = useState('');
  const [count, setCount] = useState<5 | 10 | 15 | 20>(5);
  const [difficulty, setDifficulty] = useState('');
  const [durationMin, setDurationMin] = useState<number | ''>(20);
  const [seedInput, setSeedInput] = useState('');

  const [session, setSession] = useState<ExamSessionStart | null>(null);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [flagged, setFlagged] = useState<Record<string, boolean>>({});
  const [remainingSec, setRemainingSec] = useState<number | null>(null);
  const [elapsedSec, setElapsedSec] = useState(0);

  const [report, setReport] = useState<ExamReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [submitFailed, setSubmitFailed] = useState(false);
  const [error, setError] = useState('');

  const [consent, setConsent] = useState(false);
  const [history, setHistory] = useState<LocalExamRecord[]>([]);

  useEffect(() => {
    if (!session || report) return;
    const id = setInterval(() => {
      setElapsedSec((e) => e + 1);
      if (remainingSec !== null) {
        setRemainingSec((r) => {
          if (r === null) return null;
          if (r <= 1) {
            void submitExam();
            return 0;
          }
          return r - 1;
        });
      }
    }, 1000);
    return () => clearInterval(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [session, report, remainingSec !== null]);

  async function startExam() {
    setLoading(true);
    setError('');
    setReport(null);
    setSubmitFailed(false);
    try {
      const parsedSeed = seedInput.trim() ? Number(seedInput.trim()) : null;
      const data = (await requestJson(
        '/api/exam/start',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            discipline: discipline || null,
            count,
            difficulty: difficulty || null,
            duration_minutes: durationMin === '' ? null : durationMin,
            seed: parsedSeed,
          }),
        },
        t
      )) as ExamSessionStart;
      setSession(data);
      setCurrentIdx(0);
      setAnswers({});
      setFlagged({});
      setElapsedSec(0);
      setRemainingSec(data.duration_seconds);
    } catch (err) {
      setError(err instanceof Error ? err.message : t.networkError);
    } finally {
      setLoading(false);
    }
  }

  async function submitExam() {
    if (!session || loading) return;
    setLoading(true);
    setError('');
    setSubmitFailed(false);
    try {
      const data = (await requestJson(
        '/api/exam/submit',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            session_id: session.session_id,
            answers,
            language,
          }),
        },
        t
      )) as ExamReport;
      setReport(data);
      if (consent) {
        const nextHist = [
          {
            date: new Date().toLocaleString(),
            score: data.score_on_20,
            elapsed: data.elapsed_seconds,
            count: session.count,
          },
          ...history,
        ].slice(0, 12);
        setHistory(nextHist);
        try {
          localStorage.setItem(HISTORY_KEY, JSON.stringify(nextHist));
        } catch {
          /* ignore storage errors */
        }
      }
    } catch (err) {
      setSubmitFailed(true);
      setError(err instanceof Error ? err.message : t.networkError);
    } finally {
      setLoading(false);
    }
  }

  function handleConsentToggle(checked: boolean) {
    setConsent(checked);
    if (checked) {
      try {
        setHistory(JSON.parse(localStorage.getItem(HISTORY_KEY) ?? '[]') as LocalExamRecord[]);
      } catch {
        setHistory([]);
      }
    }
  }

  function clearHistory() {
    setHistory([]);
    try {
      localStorage.removeItem(HISTORY_KEY);
    } catch {
      /* ignore */
    }
  }

  const displaySec = remainingSec !== null ? remainingSec : elapsedSec;
  const mm = String(Math.floor(displaySec / 60)).padStart(2, '0');
  const ss = String(displaySec % 60).padStart(2, '0');
  const currentQ = session?.questions[currentIdx];

  return (
    <section id="workspace" className="workspace" aria-label={t.title}>
      <div className="workspace-top">
        <div>
          <span className="tag">{t.tag}</span>
          <h2>{t.title}</h2>
        </div>
        <span className="step-count" dir="ltr">
          {mm}:{ss}
        </span>
      </div>

      {!session && (
        <div>
          <div className="param-grid">
            <label>
              {t.discipline}
              <select value={discipline} onChange={(e) => setDiscipline(e.target.value)}>
                <option value="">{t.multi}</option>
                <option value="calculus">Calculus</option>
                <option value="linear_algebra">Linear algebra</option>
                <option value="fourier">Fourier</option>
                <option value="ode">ODEs</option>
              </select>
            </label>
            <label>
              {t.count}
              <select value={count} onChange={(e) => setCount(Number(e.target.value) as 5 | 10 | 15 | 20)}>
                <option value={5}>5</option>
                <option value={10}>10</option>
                <option value={15}>15</option>
                <option value={20}>20</option>
              </select>
            </label>
            <label>
              {t.difficulty}
              <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                <option value="">{t.allDiff}</option>
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </label>
            <label>
              {t.duration}
              <select
                value={durationMin}
                onChange={(e) => setDurationMin(e.target.value === '' ? '' : Number(e.target.value))}
              >
                <option value="">{t.unlimited}</option>
                <option value={10}>{t.min10}</option>
                <option value={20}>{t.min20}</option>
                <option value={30}>{t.min30}</option>
              </select>
            </label>
            <label>
              {t.seedLabel}
              <input
                dir="ltr"
                value={seedInput}
                onChange={(e) => setSeedInput(e.target.value)}
                placeholder="e.g. 20261214"
              />
            </label>
          </div>
          <button type="button" className="primary-button" disabled={loading} onClick={() => void startExam()}>
            {t.start} ↗
          </button>
        </div>
      )}

      {session && !report && currentQ && (
        <div>
          <div className="exam-nav-pills" role="navigation" aria-label="Questions">
            {session.questions.map((q, idx) => {
              const isAnswered = Boolean((answers[q.id] ?? '').trim());
              const isFlagged = Boolean(flagged[q.id]);
              return (
                <button
                  key={q.id}
                  type="button"
                  className={`exam-pill ${idx === currentIdx ? 'current' : ''} ${
                    isAnswered ? 'answered' : ''
                  } ${isFlagged ? 'flagged' : ''}`}
                  onClick={() => setCurrentIdx(idx)}
                >
                  {idx + 1}
                  {isFlagged ? '⚑' : ''}
                </button>
              );
            })}
          </div>

          <div className="prompt">
            <div className="prompt-label" dir="ltr">
              Q{currentIdx + 1}/{session.count} · {currentQ.discipline} · {currentQ.skill} (
              {currentQ.points} pts)
            </div>
            <div className="prompt-text">{currentQ.statement}</div>
          </div>

          <div className="param-grid">
            <label className="expr-field">
              <input
                dir="ltr"
                className="exam-input"
                aria-label={`Answer Q${currentIdx + 1}`}
                placeholder={t.answerPlaceholder}
                value={answers[currentQ.id] ?? ''}
                onChange={(e) =>
                  setAnswers((prev) => ({ ...prev, [currentQ.id]: e.target.value }))
                }
              />
            </label>
          </div>

          <div className="demo-bar">
            <button
              type="button"
              className="secondary-button"
              disabled={currentIdx === 0}
              onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
            >
              {t.prev}
            </button>
            <button
              type="button"
              className="secondary-button"
              disabled={currentIdx === session.questions.length - 1}
              onClick={() => setCurrentIdx((i) => Math.min(session.questions.length - 1, i + 1))}
            >
              {t.next}
            </button>
            <button
              type="button"
              className="demo-pill warn"
              onClick={() => setFlagged((prev) => ({ ...prev, [currentQ.id]: !prev[currentQ.id] }))}
            >
              {flagged[currentQ.id] ? t.unflag : t.flag}
            </button>
          </div>

          <button
            type="button"
            className="primary-button"
            disabled={loading}
            onClick={() => void submitExam()}
          >
            {loading ? t.grading : submitFailed ? t.retrySubmit : t.submit} ↗
          </button>
        </div>
      )}

      {error && (
        <div className="error" role="alert">
          {error}
        </div>
      )}

      {report && (
        <section className="result correct" aria-live="polite">
          <h3>
            {t.scoreLabel}: <strong dir="ltr">{report.score_on_20} / 20</strong> · {t.timeUsed}:{' '}
            <span dir="ltr">{report.elapsed_seconds}s</span>
          </h3>
          {report.provisional && <p className="next-action">{t.provisionalBadge}</p>}
          {report.timed_out && <p className="next-action">{t.timedOutBadge}</p>}

          <div className="calculation" style={{ marginTop: 10 }} dir="ltr">
            <span>correct: {report.counts.correct}</span>
            <span>incorrect: {report.counts.incorrect}</span>
            <span>unanswered: {report.counts.unanswered}</span>
            <span>inconclusive: {report.counts.inconclusive}</span>
            <span>eval_error: {report.counts.evaluation_error}</span>
          </div>

          {report.weak_skills.length > 0 && (
            <div style={{ marginTop: 12 }}>
              <strong>{t.weakTitle}:</strong>
              <div className="demo-bar" style={{ marginTop: 6 }}>
                {report.weak_skills.map((sk) => (
                  <button
                    key={sk}
                    type="button"
                    className="demo-pill warn"
                    onClick={() => onPracticeSkill(sk)}
                  >
                    {t.practiceSkill}: {sk}
                  </button>
                ))}
              </div>
            </div>
          )}

          {report.insufficient_sample_skills.length > 0 && (
            <p className="next-action">
              {t.insufficientNote} {report.insufficient_sample_skills.join(', ')}
            </p>
          )}

          <div className="cp-list" style={{ marginTop: 12, flexDirection: 'column' }}>
            {report.items.map((it, idx) => (
              <div key={it.id} className="cp-chip">
                <strong>#{idx + 1}</strong> [{it.status}] {it.statement} —{' '}
                <code dir="ltr">{String(it.submitted ?? '—')}</code> (ref:{' '}
                <code dir="ltr">{it.expected_answer}</code>)
              </div>
            ))}
          </div>

          <button
            type="button"
            className="secondary-button"
            style={{ marginTop: 14 }}
            onClick={() => {
              setSession(null);
              setReport(null);
            }}
          >
            {t.restart}
          </button>
        </section>
      )}

      <div className="history-setting">
        <label>
          <input
            type="checkbox"
            checked={consent}
            onChange={(e) => handleConsentToggle(e.target.checked)}
          />
          {t.consentLabel}
        </label>
      </div>

      {consent && (
        <section className="history-panel">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3>{t.historyTitle}</h3>
            {history.length > 0 && (
              <button type="button" className="text-button" onClick={clearHistory}>
                {t.clearHistory}
              </button>
            )}
          </div>
          {history.map((h, i) => (
            <div key={i} className="history-item">
              <span dir="ltr">{h.score}/20</span>
              <span>{h.count} Q · {h.elapsed}s</span>
              <time>{h.date}</time>
            </div>
          ))}
        </section>
      )}

      <div className="privacy-note">
        <span>◈</span> {t.disclaimer}
      </div>
    </section>
  );
}
