import React, { useState } from 'react';
import { createRoot } from 'react-dom/client';
import katex from 'katex';
import 'katex/dist/katex.min.css';
import './styles.css';
import { requestJson } from './api-response.js';

type Language = 'en' | 'fr' | 'ar';
type Mode = 'antiderivative' | 'derivative';
type Result = {
  verdict: 'correct' | 'incorrect' | 'inconclusive';
  verified: boolean;
  expected: string | null;
  submitted: string;
  derivative: string | null;
  difference: string | null;
  explanation: string;
  hint: string | null;
  domain: string;
};
type Exercise = {
  id: string;
  task: Mode;
  difficulty: 'beginner' | 'intermediate' | 'advanced';
  statement: string;
  expression: string;
};
type HistoryItem = { mode: Mode; expression: string; proposed: string; verdict: string; time: string };

function MathLine({ value }: { value: string }) {
  const latex = value.replaceAll('**', '^').replaceAll('*', ' \\cdot ')
    .replace(/\bexp\b/g, '\\exp').replace(/\bsin\b/g, '\\sin')
    .replace(/\bcos\b/g, '\\cos').replace(/\btan\b/g, '\\tan')
    .replace(/\blog\b/g, '\\log').replace(/\bsqrt\b/g, '\\sqrt');
  return <span className="math" dir="ltr" dangerouslySetInnerHTML={{ __html: katex.renderToString(latex, { throwOnError: false, trust: false }) }} />;
}

const copy = {
  en: {
    study: 'YOUR MATHEMATICS STUDY PARTNER', headline: <>Understand the step.<br/><em>Own the solution.</em></>,
    intro: 'Bring your working. Get a careful check and a useful nudge, while the final step stays yours.',
    analysis: 'Mathematical analysis', linear: 'Linear algebra', fourier: 'Fourier analysis', ode: 'Differential equations',
    available: 'Available', soon: 'More tools are being prepared', task: 'Practice mode', anti: 'Antiderivative', deriv: 'Derivative',
    prompt: 'THE TASK', antiPrompt: 'Find an antiderivative of', derivPrompt: 'Find the derivative of',
    answerAnti: 'YOUR PROPOSED ANTIDERIVATIVE', answerDeriv: 'YOUR PROPOSED DERIVATIVE',
    syntax: 'Use x, + − * / ^ and exp(·), sin(·), cos(·), log(·), sqrt(·).', check: 'Check my answer', checking: 'Checking your work…',
    correct: 'That works.', wrong: 'There is a step to revisit.', unsure: 'We need another way to check.',
    verified: 'SYMBOLICALLY VERIFIED', revisit: 'REVIEW THIS STEP', inconclusive: 'CHECK INCONCLUSIVE',
    hint: 'A hint, without the answer', proof: 'Deterministic symbolic check', noAnswer: 'No answer revealed',
    limits: 'Supported domain and limits', privacy: 'Your work is checked with a deterministic engine. No login or paid AI provider needed.',
    footer: 'BUILT FOR UNIVERSITY MATHEMATICS', footer2: 'LEARN · VERIFY · UNDERSTAND',
    exercises: 'Practice set', difficulty: 'Difficulty', beginner: 'Beginner', intermediate: 'Intermediate', advanced: 'Advanced',
    generate: 'Get an exercise', next: 'Another exercise', hintLevel: 'Hint detail', level1: 'Conceptual', level2: 'Rule', level3: 'Worked step',
    historyOpt: 'Save recent checks on this device', history: 'Recent checks', noHistory: 'No saved checks yet.',
    taskName: 'CALCULUS · VERIFIED LOCALLY', empty: 'Enter your expression and proposed answer to begin.',
    action: 'Next: compare the symbolic step with the task.', taskAnti: 'ANTIDERIVATIVE VERIFICATION', taskDeriv: 'DERIVATIVE VERIFICATION',
    positiveDomain: 'on x > 0',
    differentiateProposal: 'd/dx (your proposal)', differentiateTask: 'd/dx (the task)',
    mismatchCheck: 'A mismatch is established; the expected expression stays hidden.',
    networkError: 'The mathematics service is unavailable. Please try again later.',
    timeoutError: 'The calculation timed out. Try a simpler expression.', busyError: 'The service is busy. Please try again shortly.', invalidError: 'Please check your mathematical input.',
  },
  fr: {
    study: 'VOTRE PARTENAIRE EN MATHÉMATIQUES', headline: <>Comprenez chaque étape.<br/><em>Trouvez votre solution.</em></>,
    intro: 'Soumettez votre démarche. Recevez une vérification précise et un indice utile, sans dévoiler la dernière étape.',
    analysis: 'Analyse mathématique', linear: 'Algèbre linéaire', fourier: 'Analyse de Fourier', ode: 'Équations différentielles',
    available: 'Disponible', soon: 'D’autres outils sont en préparation', task: 'Mode', anti: 'Primitive', deriv: 'Dérivée',
    prompt: 'LA CONSIGNE', antiPrompt: 'Trouvez une primitive de', derivPrompt: 'Calculez la dérivée de',
    answerAnti: 'VOTRE PRIMITIVE PROPOSÉE', answerDeriv: 'VOTRE DÉRIVÉE PROPOSÉE',
    syntax: 'Utilisez x, + − * / ^ et exp(·), sin(·), cos(·), log(·), sqrt(·).', check: 'Vérifier ma réponse', checking: 'Vérification…',
    correct: 'C’est correct.', wrong: 'Une étape reste à revoir.', unsure: 'La vérification est indéterminée.',
    verified: 'VÉRIFIÉ SYMBOLIQUEMENT', revisit: 'ÉTAPE À REVOIR', inconclusive: 'VÉRIFICATION INDÉTERMINÉE',
    hint: 'Un indice, sans la réponse', proof: 'Vérification symbolique déterministe', noAnswer: 'Réponse non dévoilée',
    limits: 'Domaine et limites', privacy: 'Vérification déterministe et locale. Aucun compte ni fournisseur IA payant requis.',
    footer: 'POUR LES MATHÉMATIQUES UNIVERSITAIRES', footer2: 'APPRENDRE · VÉRIFIER · COMPRENDRE',
    exercises: 'Série d’exercices', difficulty: 'Niveau', beginner: 'Débutant', intermediate: 'Intermédiaire', advanced: 'Avancé',
    generate: 'Proposer un exercice', next: 'Exercice suivant', hintLevel: 'Détail de l’indice', level1: 'Concept', level2: 'Règle', level3: 'Étape détaillée',
    historyOpt: 'Enregistrer les vérifications sur cet appareil', history: 'Vérifications récentes', noHistory: 'Aucune vérification enregistrée.',
    taskName: 'CALCUL · VÉRIFICATION LOCALE', empty: 'Saisissez une expression et une réponse proposée.',
    action: 'Étape suivante : comparez le calcul symbolique à la consigne.', taskAnti: 'VÉRIFICATION DE PRIMITIVE', taskDeriv: 'VÉRIFICATION DE DÉRIVÉE',
    positiveDomain: 'sur x > 0',
    differentiateProposal: 'd/dx (votre proposition)', differentiateTask: 'd/dx (la consigne)',
    mismatchCheck: 'Un écart est établi ; l’expression attendue reste masquée.',
    networkError: 'Le service de mathématiques est indisponible. Réessayez plus tard.',
    timeoutError: 'Le calcul a expiré. Essayez une expression plus simple.', busyError: 'Le service est occupé. Réessayez bientôt.', invalidError: 'Veuillez vérifier votre expression mathématique.',
  },
  ar: {
    study: 'شريكك في دراسة الرياضيات', headline: <>افهم الخطوة.<br/><em>اكتشف الحل بنفسك.</em></>,
    intro: 'أرسل محاولتك لتحصل على تحقق دقيق وتلميح مفيد، مع ترك الخطوة الأخيرة لك.',
    analysis: 'التحليل الرياضي', linear: 'الجبر الخطي', fourier: 'تحليل فورييه', ode: 'المعادلات التفاضلية',
    available: 'متاح', soon: 'يجري إعداد أدوات إضافية', task: 'نوع التدريب', anti: 'دالة أصلية', deriv: 'مشتقة',
    prompt: 'المسألة', antiPrompt: 'أوجد دالة أصلية لـ', derivPrompt: 'أوجد مشتقة',
    answerAnti: 'الدالة الأصلية المقترحة', answerDeriv: 'المشتقة المقترحة',
    syntax: 'استخدم x و + − * / ^ و exp(·), sin(·), cos(·), log(·), sqrt(·).', check: 'تحقق من إجابتي', checking: 'جارٍ التحقق…',
    correct: 'إجابتك صحيحة.', wrong: 'هناك خطوة تحتاج إلى مراجعة.', unsure: 'التحقق غير حاسم.',
    verified: 'تم التحقق الرمزي', revisit: 'راجع هذه الخطوة', inconclusive: 'التحقق غير حاسم',
    hint: 'تلميح دون كشف الإجابة', proof: 'تحقق رمزي حتمي', noAnswer: 'لم يتم كشف الحل',
    limits: 'المجال والقيود المدعومة', privacy: 'يتم التحقق محلياً وبطريقة حتمية. لا حاجة لحساب أو مزود ذكاء اصطناعي مدفوع.',
    footer: 'مصمم لرياضيات الجامعة', footer2: 'تعلّم · تحقّق · افهم',
    exercises: 'مجموعة تدريب', difficulty: 'المستوى', beginner: 'مبتدئ', intermediate: 'متوسط', advanced: 'متقدم',
    generate: 'تمرين جديد', next: 'تمرين آخر', hintLevel: 'تفصيل التلميح', level1: 'مفاهيمي', level2: 'قاعدة', level3: 'خطوة مفصلة',
    historyOpt: 'احفظ آخر عمليات التحقق على هذا الجهاز', history: 'عمليات حديثة', noHistory: 'لا توجد عمليات محفوظة بعد.',
    taskName: 'التفاضل والتكامل · تحقق محلي', empty: 'أدخل التعبير والإجابة المقترحة للبدء.',
    action: 'الخطوة التالية: قارن الحساب الرمزي بالمسألة.', taskAnti: 'التحقق من دالة أصلية', taskDeriv: 'التحقق من مشتقة',
    positiveDomain: 'على x > 0',
    differentiateProposal: 'مشتقة اقتراحك', differentiateTask: 'مشتقة التعبير المطلوب',
    mismatchCheck: 'ثبت وجود اختلاف؛ والتعبير المتوقع محجوب.',
    networkError: 'خدمة الرياضيات غير متاحة. حاول لاحقاً.',
    timeoutError: 'انتهت مهلة الحساب. جرّب تعبيراً أبسط.', busyError: 'الخدمة مشغولة. حاول بعد قليل.', invalidError: 'يرجى التحقق من التعبير الرياضي.',
  },
} as const;

function App() {
  const [language, setLanguage] = useState<Language>('en');
  const [mode, setMode] = useState<Mode>('antiderivative');
  const [expression, setExpression] = useState('x*exp(x^2)');
  const [proposed, setProposed] = useState('exp(x^2)');
  const [hintLevel, setHintLevel] = useState(1);
  const [difficulty, setDifficulty] = useState<Exercise['difficulty']>('beginner');
  const [exercises, setExercises] = useState<Exercise[]>([]);
  const [exerciseIndex, setExerciseIndex] = useState(0);
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [saveHistory, setSaveHistory] = useState(false);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const t = copy[language];
  const rtl = language === 'ar';
  const currentExercise = exercises[exerciseIndex];

  async function loadExercises(next = false) {
    setError('');
    try {
      const data = await requestJson('/api/exercises/generate', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ seed: 20261212, count: 20, difficulty }),
      }, t) as { exercises: Exercise[] };
      const pool = data.exercises;
      if (!pool.length) throw new Error(t.networkError);
      setExercises(pool);
      const index = next && exercises.length ? (exerciseIndex + 1) % pool.length : 0;
      setExerciseIndex(index);
      const selected = pool[index];
      setMode(selected.task);
      setExpression(selected.expression);
      setProposed('');
      setResult(null);
    } catch (err) { setError(err instanceof TypeError ? t.networkError : err instanceof Error ? err.message : t.networkError); }
  }

  async function verify(event: React.FormEvent) {
    event.preventDefault(); setLoading(true); setError('');
    try {
      const anti = mode === 'antiderivative';
      const data = await requestJson(anti ? '/api/calculus/verify-antiderivative' : '/api/calculus/derivative', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(anti
          ? { integrand: expression, proposed, reveal_answer: false, language, hint_level: hintLevel }
          : { expression, proposed, language, hint_level: hintLevel }),
      }, t);
      setResult(data as Result);
      if (saveHistory) {
        const item = { mode, expression, proposed, verdict: data.verdict, time: new Date().toLocaleString() };
        const stored = [...history, item].slice(-8);
        setHistory(stored);
        try { localStorage.setItem('mathmentor-recent-checks', JSON.stringify(stored)); } catch { /* Private browsing may disable storage. */ }
      }
    } catch (err) { setError(err instanceof TypeError ? t.networkError : err instanceof Error ? err.message : t.networkError); }
    finally { setLoading(false); }
  }

  function toggleHistory(enabled: boolean) {
    setSaveHistory(enabled);
    if (enabled) {
      try { setHistory(JSON.parse(localStorage.getItem('mathmentor-recent-checks') ?? '[]') as HistoryItem[]); }
      catch { setHistory([]); }
    }
  }

  return <main className="page" dir={rtl ? 'rtl' : 'ltr'} lang={language}>
    <header className="topbar">
      <a className="brand" href="#top" aria-label="MathMentor AI home"><span className="brand-mark">∑</span><span>MathMentor <b>AI</b></span></a>
      <div className="top-meta"><span className="status-dot"/><span>{t.available}</span>
        <select aria-label="Language" className="language" value={language} onChange={e => setLanguage(e.target.value as Language)}><option value="en">EN</option><option value="fr">FR</option><option value="ar">عر</option></select>
      </div>
    </header>
    <section id="top" className="hero"><div className="eyebrow">{t.study}</div><h1>{t.headline}</h1><p>{t.intro}</p></section>
    <nav className="subject-nav" aria-label="Mathematics subjects">
      <a className="subject active" href="#workspace"><span className="subject-icon">∫</span><span>{t.analysis}<small>{t.available}</small></span></a>
      <div className="subject muted"><span className="subject-icon">▦</span><span>{t.linear}<small>{t.soon}</small></span></div>
      <div className="subject muted"><span className="subject-icon">∿</span><span>{t.fourier}<small>{t.soon}</small></span></div>
      <div className="subject muted"><span className="subject-icon">y′</span><span>{t.ode}<small>{t.soon}</small></span></div>
    </nav>
    <section id="workspace" className="workspace" aria-label={t.analysis}>
      <div className="workspace-top"><div><span className="tag">{t.taskName}</span><h2>{t.analysis}</h2></div><span className="step-count" dir="ltr">01 <span>/ 03</span></span></div>
      <div className="practice-tools">
        <label>{t.task}<select value={mode} onChange={e => { setMode(e.target.value as Mode); setExercises([]); setResult(null); }}><option value="antiderivative">{t.anti}</option><option value="derivative">{t.deriv}</option></select></label>
        <label>{t.difficulty}<select value={difficulty} onChange={e => setDifficulty(e.target.value as Exercise['difficulty'])}><option value="beginner">{t.beginner}</option><option value="intermediate">{t.intermediate}</option><option value="advanced">{t.advanced}</option></select></label>
        <button className="secondary-button" type="button" onClick={() => void loadExercises(false)}>{t.generate}</button>
        {currentExercise && <button className="text-button" type="button" onClick={() => void loadExercises(true)}>{t.next} →</button>}
      </div>
      <div className="prompt"><div className="prompt-label">{t.prompt}</div><div className="prompt-text">{mode === 'antiderivative' ? t.antiPrompt : t.derivPrompt} <MathLine value={expression}/>{currentExercise?.statement.includes(' on x > 0') && <span>{t.positiveDomain}</span>}</div></div>
      <form onSubmit={verify}>
        <label htmlFor="answer">{mode === 'antiderivative' ? t.answerAnti : t.answerDeriv}</label>
        <div className="answer-wrap"><span className="integral-mark" aria-hidden="true">{mode === 'antiderivative' ? '∫' : 'd/dx'}</span><input dir="ltr" id="answer" value={proposed} onChange={e => setProposed(e.target.value)} aria-describedby="syntax-note" required maxLength={240}/><span className="dx" aria-hidden="true">{mode === 'antiderivative' ? 'dx' : '′'}</span></div>
        <div id="syntax-note" className="syntax-note">{t.syntax}</div>
        <div className="hint-level"><label htmlFor="hint-level">{t.hintLevel}</label><select id="hint-level" value={hintLevel} onChange={e => setHintLevel(Number(e.target.value))}><option value={1}>{t.level1}</option><option value={2}>{t.level2}</option><option value={3}>{t.level3}</option></select></div>
        <button className="primary-button" type="submit" disabled={loading}>{loading ? t.checking : t.check}<span aria-hidden="true">↗</span></button>
      </form>
      {error && <div className="error" role="alert">{error}</div>}
      {result && <section className={`result ${result.verdict}`} aria-live="polite">
        <div className="result-title"><span className="result-icon">{result.verdict === 'correct' ? '✓' : result.verdict === 'incorrect' ? '↗' : '?'}</span><div><span className="result-label">{result.verified ? t.verified : result.verdict === 'incorrect' ? t.revisit : t.inconclusive}</span><h3>{result.verdict === 'correct' ? t.correct : result.verdict === 'incorrect' ? t.wrong : t.unsure}</h3></div></div>
        <p>{result.explanation}</p>
        <div className="calculation"><span>{mode === 'antiderivative' ? t.differentiateProposal : t.differentiateTask}</span>{result.derivative ? <MathLine value={result.derivative}/> : <span>{t.mismatchCheck}</span>}</div>
        {!result.verified && result.hint && <div className="hint"><span className="hint-bulb">✳</span><div><b>{t.hint}</b><p>{result.hint}</p></div></div>}
        {!result.verified && <p className="next-action">{t.action}</p>}
        <div className="verification-proof"><span className="proof-pulse"/> {t.proof} <span>·</span> {t.noAnswer}</div>
        <details><summary>{t.limits}</summary><p dir="auto">{result.domain}</p></details>
      </section>}
      <div className="privacy-note"><span>◈</span> {t.privacy}</div>
      <div className="history-setting"><label><input type="checkbox" checked={saveHistory} onChange={e => toggleHistory(e.target.checked)}/>{t.historyOpt}</label></div>
      {saveHistory && <section className="history-panel"><h3>{t.history}</h3>{history.length ? history.slice().reverse().map((item, index) => <div className="history-item" key={`${item.time}-${index}`}><span>{item.verdict}</span><span><MathLine value={item.expression}/></span><time>{item.time}</time></div>) : <p>{t.noHistory}</p>}</section>}
    </section>
    <footer><span>{t.footer}</span><span>{t.footer2}</span></footer>
  </main>;
}

createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);
