import React, { useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import katex from 'katex';
import 'katex/dist/katex.min.css';
import './styles.css';
import { requestJson } from './api-response.js';
import {
  CalculusMode,
  DEMO_PRESETS,
  Language,
  LimitDirection,
  MODE_LABELS,
} from './calculus-data.js';
import { ExamCenterWorkspace } from './components/ExamCenterWorkspace.js';
import { FourierWorkspace } from './components/FourierWorkspace.js';
import { LinearAlgebraWorkspace } from './components/LinearAlgebraWorkspace.js';
import { OdeWorkspace } from './components/OdeWorkspace.js';
import { PracticeWorkspace } from './components/PracticeWorkspace.js';
import { VisualizationsWorkspace } from './components/VisualizationsWorkspace.js';

type Subject =
  | 'calculus'
  | 'linear'
  | 'fourier'
  | 'ode'
  | 'visualizations'
  | 'practice'
  | 'exam';

type CriticalPointItem = { x: string; value: string; classification: string };

type Result = {
  verdict: 'correct' | 'incorrect' | 'inconclusive';
  verified: boolean;
  expected?: string | null;
  submitted?: string;
  derivative?: string | null;
  explanation: string;
  hint?: string | null;
  domain?: string;
  left_limit?: string | null;
  right_limit?: string | null;
  continuity_status?: string;
  limit_status?: string;
  critical_points?: CriticalPointItem[];
  method?: string;
};

type Exercise = {
  id: string;
  task: 'antiderivative' | 'derivative';
  difficulty: 'beginner' | 'intermediate' | 'advanced';
  statement: string;
  expression: string;
};

type HistoryItem = {
  mode: CalculusMode;
  expression: string;
  proposed: string;
  verdict: string;
  time: string;
};

const CALCULUS_MODES: CalculusMode[] = [
  'derivative',
  'antiderivative',
  'definite_integral',
  'limit',
  'continuity',
  'taylor',
  'critical_points',
];

function MathLine({ value }: { value: string }) {
  const latex = value
    .replaceAll('**', '^')
    .replaceAll('*', ' \\cdot ')
    .replace(/\bexp\b/g, '\\exp')
    .replace(/\bsin\b/g, '\\sin')
    .replace(/\bcos\b/g, '\\cos')
    .replace(/\btan\b/g, '\\tan')
    .replace(/\blog\b/g, '\\log')
    .replace(/\bsqrt\b/g, '\\sqrt');
  return (
    <span
      className="math"
      dir="ltr"
      dangerouslySetInnerHTML={{
        __html: katex.renderToString(latex, { throwOnError: false, trust: false }),
      }}
    />
  );
}

const MATH_TOKEN_RE =
  /((?:[A-Za-z0-9_]+\()?[A-Za-z0-9_()+\-/.]*(?:\*\*|\*|\^)[A-Za-z0-9_()+\-*/.^]*|(?:exp|sin|cos|tan|log|sqrt)\([A-Za-z0-9_+\-*/.^()]+\))/g;

function RichMathText({ text }: { text: string }) {
  const parts = text.split(MATH_TOKEN_RE);
  return (
    <>
      {parts.map((part, index) =>
        index % 2 === 1 && part ? (
          <MathLine key={index} value={part} />
        ) : (
          <React.Fragment key={index}>{part}</React.Fragment>
        )
      )}
    </>
  );
}

const copy = {
  en: {
    study: 'YOUR MATHEMATICS STUDY PARTNER',
    headline: (
      <>
        Understand the step.
        <br />
        <em>Own the solution.</em>
      </>
    ),
    intro:
      'Bring your working. Get a careful symbolic check and progressive hints, while the final step stays yours.',
    analysis: 'Mathematical analysis',
    linear: 'Linear algebra',
    fourier: 'Fourier analysis',
    ode: 'Differential equations',
    available: 'Available',
    odeBadge: 'Substitution verifier',
    vizTab: 'Visualizations',
    vizBadge: 'Math lab',
    practiceTab: 'Practice Center',
    practiceBadge: '32 families',
    examTab: 'Exam Center',
    examBadge: 'Timed /20',
    soon: 'More tools are being prepared',
    apiReady: 'API READY · UI IN PREPARATION',
    backToCalculus: 'Open Mathematical analysis',
    linearSummary:
      'Bounded matrix arithmetic, transpose, determinant, rank, inverse, eigenpairs, and linear systems up to 8×8 are live on the API. Interactive matrix grid coming in AGY.03.',
    fourierSummary:
      'Exact Fourier coefficients, parity classification, canonical partial sums (1–20 harmonics on [-π, π]), and numeric previews are live on the API. Interactive workspace coming in AGY.04.',
    odeSummary:
      'Experimental substitution verification for y′ = f(x, y) and constant-coefficient second-order linear ODEs with initial conditions is live on the API. Interactive workspace coming in AGY.04.',
    taskName: 'CALCULUS · UNIVERSITY WORKSPACE',
    exprLabel: 'MATHEMATICAL EXPRESSION f(x)',
    orderLabel: 'Derivative order (1–8)',
    lowerLabel: 'Lower bound a',
    upperLabel: 'Upper bound b',
    pointLabel: 'Point x₀',
    directionLabel: 'Direction',
    dirBoth: 'Two-sided',
    dirLeft: 'Left (x₀⁻)',
    dirRight: 'Right (x₀⁺)',
    degreeLabel: 'Taylor degree (0–12)',
    prompt: 'THE TASK',
    prompts: {
      derivative: 'Find the derivative of',
      antiderivative: 'Find an antiderivative of',
      definite_integral: 'Evaluate the definite integral of',
      limit: 'Find the limit of',
      continuity: 'Check continuity & continuous extension of',
      taylor: 'Find the Taylor polynomial of',
      critical_points: 'Find all real stationary points (f′(x) = 0) of',
    },
    answerLabels: {
      derivative: 'YOUR PROPOSED DERIVATIVE',
      antiderivative: 'YOUR PROPOSED ANTIDERIVATIVE (+ C)',
      definite_integral: 'YOUR PROPOSED EXACT VALUE',
      limit: 'YOUR PROPOSED LIMIT (OR DNE)',
      continuity: 'PROPOSED CONTINUOUS EXTENSION f(x₀)',
      taylor: 'YOUR PROPOSED TAYLOR POLYNOMIAL',
      critical_points: 'PROPOSED STATIONARY x-VALUES (COMMA-SEPARATED)',
    },
    syntax: 'Use x, + − * / ^ and ',
    syntaxFuncs: 'exp(·), sin(·), cos(·), log(·), sqrt(·).',
    check: 'Check my answer',
    checking: 'Checking your work…',
    revealSolution: 'Reveal solution',
    revealedLabel: 'Expected symbolic result',
    demoBar: 'Pedagogical demo:',
    demoCorrect: 'Try correct answer',
    demoIncorrect: 'Try incorrect answer',
    correct: 'That works.',
    wrong: 'There is a step to revisit.',
    unsure: 'We need another way to check.',
    verified: 'SYMBOLICALLY VERIFIED',
    revisit: 'REVIEW THIS STEP',
    inconclusive: 'CHECK INCONCLUSIVE',
    hint: 'A hint, without the answer',
    proof: 'Deterministic symbolic check',
    noAnswer: 'No answer revealed',
    answerShown: 'Solution revealed on request',
    limits: 'Domain, rigor & engine limits',
    constantNote: 'Valid up to an additive constant + C on each connected domain interval.',
    improperNote:
      'Improper or divergent integrals outside exact finite support are rejected rather than approximated.',
    privacy: 'Your work is checked with a deterministic SymPy engine. No login or paid AI provider needed.',
    footer: 'BUILT FOR UNIVERSITY MATHEMATICS',
    footer2: 'LEARN · VERIFY · UNDERSTAND',
    difficulty: 'Difficulty',
    beginner: 'Beginner',
    intermediate: 'Intermediate',
    advanced: 'Advanced',
    generate: 'Get an exercise',
    next: 'Another exercise',
    hintLevel: 'Hint detail',
    level1: 'Conceptual',
    level2: 'Rule',
    level3: 'Worked step',
    historyOpt: 'Save recent checks on this device',
    history: 'Recent checks',
    noHistory: 'No saved checks yet.',
    action: 'Next: compare the symbolic step with the task.',
    differentiateProposal: 'd/dx (your proposal)',
    differentiateTask: 'd/dx (the task)',
    oneSidedLimits: 'One-sided limits',
    leftLabel: 'Left',
    rightLabel: 'Right',
    stationaryList: 'Classified stationary points',
    localMin: 'Local minimum',
    localMax: 'Local maximum',
    inconclusivePt: 'Inconclusive',
    mismatchCheck: 'A mismatch is established; the expected expression stays hidden.',
    positiveDomain: 'on x > 0',
    networkError: 'The mathematics service is unavailable. Please try again later.',
    timeoutError: 'The calculation timed out. Try a simpler expression.',
    busyError: 'The service is busy. Please try again shortly.',
    invalidError: 'Please check your mathematical input.',
  },
  fr: {
    study: 'VOTRE PARTENAIRE EN MATHÉMATIQUES',
    headline: (
      <>
        Comprenez chaque étape.
        <br />
        <em>Trouvez votre solution.</em>
      </>
    ),
    intro:
      'Soumettez votre démarche. Recevez une vérification symbolique rigoureuse et des indices progressifs, sans dévoiler la solution prématurément.',
    analysis: 'Analyse mathématique',
    linear: 'Algèbre linéaire',
    fourier: 'Analyse de Fourier',
    ode: 'Équations différentielles',
    available: 'Disponible',
    odeBadge: 'Vérif. substitution',
    vizTab: 'Visualisations',
    vizBadge: 'Laboratoire',
    practiceTab: 'Practice Center',
    practiceBadge: '32 familles',
    examTab: 'Exam Center',
    examBadge: 'Chronométré /20',
    soon: 'D’autres outils sont en préparation',
    apiReady: 'API PRÊTE · INTERFACE EN PRÉPARATION',
    backToCalculus: 'Ouvrir l’analyse mathématique',
    linearSummary:
      'Calcul matriciel borné, transposée, déterminant, rang, inverse, valeurs/vecteurs propres et systèmes linéaires jusqu’à 8×8 sont actifs sur l’API. Grille interactive prévue en AGY.03.',
    fourierSummary:
      'Coefficients de Fourier exacts, parité, sommes partielles (1–20 harmoniques sur [-π, π]) et aperçus numériques sont actifs sur l’API. Interface dédiée prévue en AGY.04.',
    odeSummary:
      'Vérification expérimentale par substitution pour y′ = f(x, y) et EDO linéaires du 2nd ordre à coefficients constants est active sur l’API. Interface dédiée prévue en AGY.04.',
    taskName: 'ANALYSE · ESPACE UNIVERSITAIRE',
    exprLabel: 'EXPRESSION MATHÉMATIQUE f(x)',
    orderLabel: 'Ordre de dérivation (1–8)',
    lowerLabel: 'Borne inf. a',
    upperLabel: 'Borne sup. b',
    pointLabel: 'Point x₀',
    directionLabel: 'Sens',
    dirBoth: 'Bilatérale',
    dirLeft: 'À gauche (x₀⁻)',
    dirRight: 'À droite (x₀⁺)',
    degreeLabel: 'Degré de Taylor (0–12)',
    prompt: 'LA CONSIGNE',
    prompts: {
      derivative: 'Calculez la dérivée de',
      antiderivative: 'Trouvez une primitive de',
      definite_integral: 'Calculez l’intégrale définie de',
      limit: 'Déterminez la limite de',
      continuity: 'Étudiez la continuité et le prolongement de',
      taylor: 'Déterminez le polynôme de Taylor de',
      critical_points: 'Trouvez les points stationnaires réels (f′(x) = 0) de',
    },
    answerLabels: {
      derivative: 'VOTRE DÉRIVÉE PROPOSÉE',
      antiderivative: 'VOTRE PRIMITIVE PROPOSÉE (+ C)',
      definite_integral: 'VOTRE VALEUR EXACTE PROPOSÉE',
      limit: 'VOTRE LIMITE PROPOSÉE (OU DNE)',
      continuity: 'PROLONGEMENT PAR CONTINUITÉ PROPOSÉ f(x₀)',
      taylor: 'VOTRE POLYNÔME DE TAYLOR PROPOSÉ',
      critical_points: 'ABSCISSES STATIONNAIRES (SÉPARÉES PAR DES VIRGULES)',
    },
    syntax: 'Utilisez x, + − * / ^ et ',
    syntaxFuncs: 'exp(·), sin(·), cos(·), log(·), sqrt(·).',
    check: 'Vérifier ma réponse',
    checking: 'Vérification…',
    revealSolution: 'Afficher la solution',
    revealedLabel: 'Résultat symbolique attendu',
    demoBar: 'Démo pédagogique :',
    demoCorrect: 'Tester réponse correcte',
    demoIncorrect: 'Tester réponse incorrecte',
    correct: 'C’est correct.',
    wrong: 'Une étape reste à revoir.',
    unsure: 'La vérification est indéterminée.',
    verified: 'VÉRIFIÉ SYMBOLIQUEMENT',
    revisit: 'ÉTAPE À REVOIR',
    inconclusive: 'VÉRIFICATION INDÉTERMINÉE',
    hint: 'Un indice, sans la réponse',
    proof: 'Vérification symbolique déterministe',
    noAnswer: 'Réponse non dévoilée',
    answerShown: 'Solution affichée sur demande',
    limits: 'Domaine, rigueur et limites du moteur',
    constantNote: 'Valable à une constante additive + C près sur chaque intervalle du domaine.',
    improperNote:
      'Les intégrales impropres ou divergentes hors support exact fini sont rejetées plutôt qu’approximées.',
    privacy: 'Vérification déterministe via SymPy. Aucun compte ni fournisseur IA payant requis.',
    footer: 'POUR LES MATHÉMATQUES UNIVERSITAIRES',
    footer2: 'APPRENDRE · VÉRIFIER · COMPRENDRE',
    difficulty: 'Niveau',
    beginner: 'Débutant',
    intermediate: 'Intermédiaire',
    advanced: 'Avancé',
    generate: 'Proposer un exercice',
    next: 'Exercice suivant',
    hintLevel: 'Détail de l’indice',
    level1: 'Concept',
    level2: 'Règle',
    level3: 'Étape détaillée',
    historyOpt: 'Enregistrer les vérifications sur cet appareil',
    history: 'Vérifications récentes',
    noHistory: 'Aucune vérification enregistrée.',
    action: 'Étape suivante : comparez le calcul symbolique à la consigne.',
    differentiateProposal: 'd/dx (votre proposition)',
    differentiateTask: 'd/dx (la consigne)',
    oneSidedLimits: 'Limites unilatérales',
    leftLabel: 'Gauche',
    rightLabel: 'Droite',
    stationaryList: 'Points stationnaires classés',
    localMin: 'Minimum local',
    localMax: 'Maximum local',
    inconclusivePt: 'Indéterminé',
    mismatchCheck: 'Un écart est établi ; l’expression attendue reste masquée.',
    positiveDomain: 'sur x > 0',
    networkError: 'Le service de mathématiques est indisponible. Réessayez plus tard.',
    timeoutError: 'Le calcul a expiré. Essayez une expression plus simple.',
    busyError: 'Le service est occupé. Réessayez bientôt.',
    invalidError: 'Veuillez vérifier votre expression mathématique.',
  },
  ar: {
    study: 'شريكك في دراسة الرياضيات',
    headline: (
      <>
        افهم الخطوة.
        <br />
        <em>اكتشف الحل بنفسك.</em>
      </>
    ),
    intro: 'أرسل محاولتك لتحصل على تحقق رمزي دقيق وتلميحات متدرجة، دون كشف الحل مسبقاً.',
    analysis: 'التحليل الرياضي',
    linear: 'الجبر الخطي',
    fourier: 'تحليل فورييه',
    ode: 'المعادلات التفاضلية',
    available: 'متاح',
    odeBadge: 'تحقق بالتعويض',
    vizTab: 'التمثيلات البيانية',
    vizBadge: 'المختبر الرياضي',
    practiceTab: 'Practice Center',
    practiceBadge: '32 عائلة',
    examTab: 'Exam Center',
    examBadge: 'امتحان /20',
    soon: 'يجري إعداد أدوات إضافية',
    apiReady: 'واجهة البرمجة جاهزة · الواجهة قيد الإعداد',
    backToCalculus: 'العودة إلى التحليل الرياضي',
    linearSummary:
      'العمليات المصفوفية المحدودة والمحدد والرتبة والمعكوس والقيم الذاتية والأنظمة الخطية حتى 8×8 متاحة عبر الخادم. المحرر التفاعلي قادم في AGY.03.',
    fourierSummary:
      'معاملات فورييه الدقيقة والتكافؤ والمجاميع الجزئية (1–20 توافقياً على [-π, π]) متاحة عبر الخادم. الواجهة التفاعلية قادمة في AGY.04.',
    odeSummary:
      'التحقق التجريبي بالتعويض للمعادلات التفاضلية من الرتبة الأولى والثانية ذات المعاملات الثابتة متاح عبر الخادم. الواجهة قادمة في AGY.04.',
    taskName: 'التحليل الرياضي · فضاء جامعي',
    exprLabel: 'التعبير الرياضي f(x)',
    orderLabel: 'رتبة الاشتقاق (1–8)',
    lowerLabel: 'الحد الأدنى a',
    upperLabel: 'الحد الأعلى b',
    pointLabel: 'النقطة x₀',
    directionLabel: 'الاتجاه',
    dirBoth: 'من الجهتين',
    dirLeft: 'من اليسار (x₀⁻)',
    dirRight: 'من اليمين (x₀⁺)',
    degreeLabel: 'درجة تايلور (0–12)',
    prompt: 'المسألة',
    prompts: {
      derivative: 'أوجد مشتقة',
      antiderivative: 'أوجد دالة أصلية لـ',
      definite_integral: 'احسب التكامل المحدد لـ',
      limit: 'أوجد نهاية',
      continuity: 'تحقق من الاتصال والتمديد بالاتصال لـ',
      taylor: 'أوجد كثير حدود تايلور لـ',
      critical_points: 'أوجد النقاط الحرجة الحقيقية (f′(x) = 0) لـ',
    },
    answerLabels: {
      derivative: 'المشتقة المقترحة',
      antiderivative: 'الدالة الأصلية المقترحة (+ C)',
      definite_integral: 'القيمة الدقيقة المقترحة',
      limit: 'النهاية المقترحة (أو DNE)',
      continuity: 'قيمة التمديد بالاتصال f(x₀)',
      taylor: 'كثير حدود تايلور المقترح',
      critical_points: 'قيم x الحرجة (مفصولة بفاصلة)',
    },
    syntax: 'استخدم x و + − * / ^ و ',
    syntaxFuncs: 'exp(·), sin(·), cos(·), log(·), sqrt(·).',
    check: 'تحقق من إجابتي',
    checking: 'جارٍ التحقق…',
    revealSolution: 'إظهار الحل عند الطلب',
    revealedLabel: 'النتيجة الرمزية المتوقعة',
    demoBar: 'عرض تعليمي:',
    demoCorrect: 'تجربة إجابة صحيحة',
    demoIncorrect: 'تجربة إجابة خاطئة',
    correct: 'إجابتك صحيحة.',
    wrong: 'هناك خطوة تحتاج إلى مراجعة.',
    unsure: 'التحقق غير حاسم.',
    verified: 'تم التحقق الرمزي',
    revisit: 'راجع هذه الخطوة',
    inconclusive: 'التحقق غير حاسم',
    hint: 'تلميح دون كشف الإجابة',
    proof: 'تحقق رمزي حتمي',
    noAnswer: 'لم يتم كشف الحل',
    answerShown: 'تم إظهار الحل بناءً على طلبك',
    limits: 'المجال والدقة وحدود المحرك',
    constantNote: 'صالح مع ثابت تكامل اختياري + C على كل مجال متصل.',
    improperNote: 'التكاملات المعتلة أو المتباعدة خارج الدعم الدقيق تُرفض بدلاً من تقريبها.',
    privacy: 'يتم التحقق محلياً عبر SymPy وبطريقة حتمية. لا حاجة لحساب أو ذكاء اصطناعي مدفوع.',
    footer: 'مصمم لرياضيات الجامعة',
    footer2: 'تعلّم · تحقّق · افهم',
    difficulty: 'المستوى',
    beginner: 'مبتدئ',
    intermediate: 'متوسط',
    advanced: 'متقدم',
    generate: 'تمرين جديد',
    next: 'تمرين آخر',
    hintLevel: 'تفصيل التلميح',
    level1: 'مفاهيمي',
    level2: 'قاعدة',
    level3: 'خطوة مفصلة',
    historyOpt: 'احفظ آخر عمليات التحقق على هذا الجهاز',
    history: 'عمليات حديثة',
    noHistory: 'لا توجد عمليات محفوظة بعد.',
    action: 'الخطوة التالية: قارن الحساب الرمزي بالمسألة.',
    differentiateProposal: 'مشتقة اقتراحك',
    differentiateTask: 'مشتقة التعبير المطلوب',
    oneSidedLimits: 'النهايتان الجانبيتان',
    leftLabel: 'يسار',
    rightLabel: 'يمين',
    stationaryList: 'تصنيف النقاط الحرجة',
    localMin: 'قيمة صغرى محلية',
    localMax: 'قيمة عظمى محلية',
    inconclusivePt: 'غير حاسم',
    mismatchCheck: 'ثبت وجود اختلاف؛ والتعبير المتوقع محجوب.',
    positiveDomain: 'على x > 0',
    networkError: 'خدمة الرياضيات غير متاحة. حاول لاحقاً.',
    timeoutError: 'انتهت مهلة الحساب. جرّب تعبيراً أبسط.',
    busyError: 'الخدمة مشغولة. حاول بعد قليل.',
    invalidError: 'يرجى التحقق من التعبير الرياضي.',
  },
} as const;

function App() {
  const [language, setLanguage] = useState<Language>('en');
  const [subject, setSubject] = useState<Subject>('calculus');
  const [practiceSkill, setPracticeSkill] = useState<string | null>(null);
  const [mode, setMode] = useState<CalculusMode>('antiderivative');
  const [expression, setExpression] = useState('x*exp(x^2)');
  const [proposed, setProposed] = useState('exp(x^2)');
  const [order, setOrder] = useState(2);
  const [lower, setLower] = useState('0');
  const [upper, setUpper] = useState('1');
  const [point, setPoint] = useState('0');
  const [direction, setDirection] = useState<LimitDirection>('both');
  const [degree, setDegree] = useState(4);
  const [hintLevel, setHintLevel] = useState(1);
  const [difficulty, setDifficulty] = useState<Exercise['difficulty']>('beginner');
  const [exercises, setExercises] = useState<Exercise[]>([]);
  const [exerciseIndex, setExerciseIndex] = useState(0);
  const [result, setResult] = useState<Result | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [saveHistory, setSaveHistory] = useState(false);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const answerRef = useRef<HTMLInputElement>(null);
  const t = copy[language];
  const rtl = language === 'ar';
  const currentExercise = exercises[exerciseIndex];

  function switchMode(nextMode: CalculusMode, useIncorrectDemo = false) {
    const preset = DEMO_PRESETS[nextMode];
    setMode(nextMode);
    setExpression(preset.expression);
    if (preset.order !== undefined) setOrder(preset.order);
    if (preset.lower !== undefined) setLower(preset.lower);
    if (preset.upper !== undefined) setUpper(preset.upper);
    if (preset.point !== undefined) setPoint(preset.point);
    if (preset.direction !== undefined) setDirection(preset.direction);
    if (preset.degree !== undefined) setDegree(preset.degree);
    setProposed(useIncorrectDemo ? preset.incorrectAnswer : preset.correctAnswer);
    setExercises([]);
    setResult(null);
    setError('');
  }

  function insertSymbol(snippet: string, cursorBack = 0) {
    const input = answerRef.current;
    if (!input) {
      setProposed((prev) => prev + snippet);
      return;
    }
    const start = input.selectionStart ?? proposed.length;
    const end = input.selectionEnd ?? proposed.length;
    const nextValue = proposed.slice(0, start) + snippet + proposed.slice(end);
    setProposed(nextValue);
    const nextPos = start + snippet.length - cursorBack;
    requestAnimationFrame(() => {
      input.focus();
      input.setSelectionRange(nextPos, nextPos);
    });
  }

  async function loadExercises(next = false) {
    setError('');
    try {
      const data = (await requestJson(
        '/api/exercises/generate',
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ seed: 20261212, count: 20, difficulty }),
        },
        t
      )) as { exercises: Exercise[] };
      const pool = data.exercises;
      if (!pool.length) throw new Error(t.networkError);
      setExercises(pool);
      const index = next && exercises.length ? (exerciseIndex + 1) % pool.length : 0;
      setExerciseIndex(index);
      const selected = pool[index];
      setMode(selected.task);
      if (selected.task === 'derivative') setOrder(1);
      setExpression(selected.expression);
      setProposed('');
      setResult(null);
    } catch (err) {
      setError(
        err instanceof TypeError ? t.networkError : err instanceof Error ? err.message : t.networkError
      );
    }
  }

  async function submitCheck(revealAnswer = false) {
    setLoading(true);
    setError('');
    if (!revealAnswer) setResult(null);
    try {
      let endpoint = '/api/calculus/verify-antiderivative';
      let payload: Record<string, unknown> = {};
      if (mode === 'antiderivative') {
        endpoint = '/api/calculus/verify-antiderivative';
        payload = {
          integrand: expression,
          proposed,
          reveal_answer: revealAnswer,
          language,
          hint_level: hintLevel,
        };
      } else if (mode === 'derivative') {
        if (order === 1 && !revealAnswer) {
          endpoint = '/api/calculus/derivative';
          payload = { expression, proposed, language, hint_level: hintLevel };
        } else {
          endpoint = '/api/calculus/higher-derivative';
          payload = {
            expression,
            order,
            proposed,
            language,
            hint_level: hintLevel,
            reveal_answer: revealAnswer,
          };
        }
      } else if (mode === 'definite_integral') {
        endpoint = '/api/calculus/definite-integral';
        payload = {
          expression,
          lower,
          upper,
          proposed,
          language,
          hint_level: hintLevel,
          reveal_answer: revealAnswer,
        };
      } else if (mode === 'limit') {
        endpoint = '/api/calculus/limit';
        payload = {
          expression,
          point,
          direction,
          proposed,
          language,
          hint_level: hintLevel,
          reveal_answer: revealAnswer,
        };
      } else if (mode === 'continuity') {
        endpoint = '/api/calculus/continuity';
        payload = {
          expression,
          point,
          extension_value: proposed,
          language,
          hint_level: hintLevel,
          reveal_answer: revealAnswer,
        };
      } else if (mode === 'taylor') {
        endpoint = '/api/calculus/taylor';
        payload = {
          expression,
          point,
          degree,
          proposed,
          language,
          hint_level: hintLevel,
          reveal_answer: revealAnswer,
        };
      } else {
        endpoint = '/api/calculus/critical-points';
        payload = {
          expression,
          proposed,
          language,
          hint_level: hintLevel,
          reveal_answer: revealAnswer,
        };
      }

      const data = (await requestJson(
        endpoint,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        },
        t
      )) as Result;

      setResult(data);
      if (saveHistory && !revealAnswer) {
        const item = {
          mode,
          expression,
          proposed,
          verdict: data.verdict,
          time: new Date().toLocaleString(),
        };
        const stored = [...history, item].slice(-8);
        setHistory(stored);
        try {
          localStorage.setItem('mathmentor-recent-checks', JSON.stringify(stored));
        } catch {
          /* Private browsing may disable storage. */
        }
      }
    } catch (err) {
      setError(
        err instanceof TypeError ? t.networkError : err instanceof Error ? err.message : t.networkError
      );
    } finally {
      setLoading(false);
    }
  }

  function verify(event: React.FormEvent) {
    event.preventDefault();
    void submitCheck(false);
  }

  function toggleHistory(enabled: boolean) {
    setSaveHistory(enabled);
    if (enabled) {
      try {
        setHistory(
          JSON.parse(localStorage.getItem('mathmentor-recent-checks') ?? '[]') as HistoryItem[]
        );
      } catch {
        setHistory([]);
      }
    }
  }

  const answerMark =
    mode === 'antiderivative'
      ? '∫'
      : mode === 'definite_integral'
        ? `∫[${lower},${upper}]`
        : mode === 'derivative'
          ? order === 1
            ? 'd/dx'
            : `d^${order}/dx^${order}`
          : mode === 'limit'
            ? 'lim'
            : mode === 'continuity'
              ? `f(${point})`
              : mode === 'taylor'
                ? `T_${degree}`
                : 'x*';

  return (
    <main className="page" dir={rtl ? 'rtl' : 'ltr'} lang={language}>
      <header className="topbar">
        <a className="brand" href="#top" aria-label="MathMentor AI home">
          <span className="brand-mark">∑</span>
          <span>
            MathMentor <b>AI</b>
          </span>
        </a>
        <div className="top-meta">
          <span className="status-dot" />
          <span>{t.available}</span>
          <select
            aria-label="Language"
            className="language"
            value={language}
            onChange={(e) => setLanguage(e.target.value as Language)}
          >
            <option value="en">EN</option>
            <option value="fr">FR</option>
            <option value="ar">عر</option>
          </select>
        </div>
      </header>

      <section id="top" className="hero">
        <div className="eyebrow">{t.study}</div>
        <h1>{t.headline}</h1>
        <p>{t.intro}</p>
      </section>

      <nav className="subject-nav subject-nav-7" aria-label="Mathematics subjects" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={subject === 'calculus'}
          className={`subject ${subject === 'calculus' ? 'active' : ''}`}
          onClick={() => setSubject('calculus')}
        >
          <span className="subject-icon">∫</span>
          <span>
            {t.analysis}
            <small>{t.available}</small>
          </span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={subject === 'linear'}
          className={`subject ${subject === 'linear' ? 'active' : ''}`}
          onClick={() => setSubject('linear')}
        >
          <span className="subject-icon">▦</span>
          <span>
            {t.linear}
            <small>{t.available}</small>
          </span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={subject === 'fourier'}
          className={`subject ${subject === 'fourier' ? 'active' : ''}`}
          onClick={() => setSubject('fourier')}
        >
          <span className="subject-icon">∿</span>
          <span>
            {t.fourier}
            <small>{t.available}</small>
          </span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={subject === 'ode'}
          className={`subject ${subject === 'ode' ? 'active' : ''}`}
          onClick={() => setSubject('ode')}
        >
          <span className="subject-icon">y′</span>
          <span>
            {t.ode}
            <small>{t.odeBadge}</small>
          </span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={subject === 'visualizations'}
          className={`subject ${subject === 'visualizations' ? 'active' : ''}`}
          onClick={() => setSubject('visualizations')}
        >
          <span className="subject-icon">📈</span>
          <span>
            {t.vizTab}
            <small>{t.vizBadge}</small>
          </span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={subject === 'practice'}
          className={`subject ${subject === 'practice' ? 'active' : ''}`}
          onClick={() => setSubject('practice')}
        >
          <span className="subject-icon">✎</span>
          <span>
            {t.practiceTab}
            <small>{t.practiceBadge}</small>
          </span>
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={subject === 'exam'}
          className={`subject ${subject === 'exam' ? 'active' : ''}`}
          onClick={() => setSubject('exam')}
        >
          <span className="subject-icon">⏱</span>
          <span>
            {t.examTab}
            <small>{t.examBadge}</small>
          </span>
        </button>
      </nav>

      {subject === 'linear' ? (
        <LinearAlgebraWorkspace language={language} />
      ) : subject === 'fourier' ? (
        <FourierWorkspace language={language} />
      ) : subject === 'ode' ? (
        <OdeWorkspace language={language} />
      ) : subject === 'visualizations' ? (
        <VisualizationsWorkspace language={language} />
      ) : subject === 'practice' ? (
        <PracticeWorkspace language={language} initialSkill={practiceSkill} />
      ) : subject === 'exam' ? (
        <ExamCenterWorkspace
          language={language}
          onPracticeSkill={(sk) => {
            setPracticeSkill(sk);
            setSubject('practice');
          }}
        />
      ) : (
        <section id="workspace" className="workspace" aria-label={t.analysis}>
          <div className="workspace-top">
            <div>
              <span className="tag">{t.taskName}</span>
              <h2>{MODE_LABELS[language][mode]}</h2>
            </div>
            <span className="step-count" dir="ltr">
              0{CALCULUS_MODES.indexOf(mode) + 1} <span>/ 07</span>
            </span>
          </div>

          <div className="submodule-tabs" role="tablist" aria-label="Calculus submodules">
            {CALCULUS_MODES.map((m) => (
              <button
                key={m}
                type="button"
                role="tab"
                aria-selected={mode === m}
                className={`submodule-tab ${mode === m ? 'active' : ''}`}
                onClick={() => switchMode(m, false)}
              >
                {MODE_LABELS[language][m]}
              </button>
            ))}
          </div>

          <div className="demo-bar">
            <span>{t.demoBar}</span>
            <button
              type="button"
              className="demo-pill"
              onClick={() => switchMode(mode, false)}
            >
              {t.demoCorrect}
            </button>
            <button
              type="button"
              className="demo-pill warn"
              onClick={() => switchMode(mode, true)}
            >
              {t.demoIncorrect}
            </button>
            {(mode === 'antiderivative' || mode === 'derivative') && (
              <div className="exercise-inline">
                <select
                  aria-label={t.difficulty}
                  value={difficulty}
                  onChange={(e) => setDifficulty(e.target.value as Exercise['difficulty'])}
                >
                  <option value="beginner">{t.beginner}</option>
                  <option value="intermediate">{t.intermediate}</option>
                  <option value="advanced">{t.advanced}</option>
                </select>
                <button className="secondary-button" type="button" onClick={() => void loadExercises(false)}>
                  {t.generate}
                </button>
                {currentExercise && (
                  <button className="text-button" type="button" onClick={() => void loadExercises(true)}>
                    {t.next} →
                  </button>
                )}
              </div>
            )}
          </div>

          <div className="prompt">
            <div className="prompt-label">{t.prompt}</div>
            <div className="prompt-text">
              {t.prompts[mode]} <MathLine value={expression} />
              {mode === 'derivative' && order > 1 && <span> (n = {order})</span>}
              {mode === 'definite_integral' && (
                <span dir="ltr">
                  {' '}
                  [{lower}, {upper}]
                </span>
              )}
              {(mode === 'limit' || mode === 'continuity' || mode === 'taylor') && (
                <span dir="ltr"> (x₀ = {point})</span>
              )}
              {mode === 'taylor' && <span dir="ltr"> (deg {degree})</span>}
              {currentExercise?.statement.includes(' on x > 0') && <span>{t.positiveDomain}</span>}
            </div>
          </div>

          <form onSubmit={verify}>
            <div className="param-grid">
              <label className="expr-field">
                {t.exprLabel}
                <input
                  dir="ltr"
                  id="expression"
                  value={expression}
                  onChange={(e) => setExpression(e.target.value)}
                  required
                  maxLength={240}
                />
              </label>

              {mode === 'derivative' && (
                <label>
                  {t.orderLabel}
                  <input
                    dir="ltr"
                    type="number"
                    min={1}
                    max={8}
                    value={order}
                    onChange={(e) => setOrder(Math.min(8, Math.max(1, Number(e.target.value) || 1)))}
                  />
                </label>
              )}

              {mode === 'definite_integral' && (
                <>
                  <label>
                    {t.lowerLabel}
                    <input
                      dir="ltr"
                      value={lower}
                      onChange={(e) => setLower(e.target.value)}
                      required
                      maxLength={60}
                    />
                  </label>
                  <label>
                    {t.upperLabel}
                    <input
                      dir="ltr"
                      value={upper}
                      onChange={(e) => setUpper(e.target.value)}
                      required
                      maxLength={60}
                    />
                  </label>
                </>
              )}

              {(mode === 'limit' || mode === 'continuity' || mode === 'taylor') && (
                <label>
                  {t.pointLabel}
                  <input
                    dir="ltr"
                    value={point}
                    onChange={(e) => setPoint(e.target.value)}
                    required
                    maxLength={60}
                  />
                </label>
              )}

              {mode === 'limit' && (
                <label>
                  {t.directionLabel}
                  <select
                    value={direction}
                    onChange={(e) => setDirection(e.target.value as LimitDirection)}
                  >
                    <option value="both">{t.dirBoth}</option>
                    <option value="left">{t.dirLeft}</option>
                    <option value="right">{t.dirRight}</option>
                  </select>
                </label>
              )}

              {mode === 'taylor' && (
                <label>
                  {t.degreeLabel}
                  <input
                    dir="ltr"
                    type="number"
                    min={0}
                    max={12}
                    value={degree}
                    onChange={(e) => setDegree(Math.min(12, Math.max(0, Number(e.target.value) || 0)))}
                  />
                </label>
              )}
            </div>

            <label htmlFor="answer">{t.answerLabels[mode]}</label>
            <div className="answer-wrap">
              <span className="integral-mark" aria-hidden="true">
                {answerMark}
              </span>
              <input
                ref={answerRef}
                dir="ltr"
                id="answer"
                value={proposed}
                onChange={(e) => setProposed(e.target.value)}
                aria-describedby="syntax-note"
                required
                maxLength={240}
              />
              <span className="dx" aria-hidden="true">
                {mode === 'antiderivative' || mode === 'definite_integral' ? 'dx' : ''}
              </span>
            </div>

            <div className="math-palette" dir="ltr" aria-label="Math symbols">
              <button type="button" onClick={() => insertSymbol('x^2')}>
                x²
              </button>
              <button type="button" onClick={() => insertSymbol('exp()', 1)}>
                exp()
              </button>
              <button type="button" onClick={() => insertSymbol('sqrt()', 1)}>
                sqrt()
              </button>
              <button type="button" onClick={() => insertSymbol('sin()', 1)}>
                sin()
              </button>
              <button type="button" onClick={() => insertSymbol('cos()', 1)}>
                cos()
              </button>
              <button type="button" onClick={() => insertSymbol('log()', 1)}>
                log()
              </button>
              <button type="button" onClick={() => insertSymbol('/')}>
                /
              </button>
              <button type="button" onClick={() => insertSymbol('^')}>
                ^
              </button>
            </div>

            <div id="syntax-note" className="syntax-note">
              {t.syntax}
              <bdi dir="ltr">{t.syntaxFuncs}</bdi>
            </div>

            <div className="hint-level">
              <label htmlFor="hint-level">{t.hintLevel}</label>
              <select
                id="hint-level"
                value={hintLevel}
                onChange={(e) => setHintLevel(Number(e.target.value))}
              >
                <option value={1}>{t.level1}</option>
                <option value={2}>{t.level2}</option>
                <option value={3}>{t.level3}</option>
              </select>
            </div>

            <button className="primary-button" type="submit" disabled={loading}>
              {loading ? t.checking : t.check}
              <span aria-hidden="true">↗</span>
            </button>
          </form>

          {error && (
            <div className="error" role="alert">
              {error}
            </div>
          )}

          {result && (
            <section className={`result ${result.verdict}`} aria-live="polite">
              <div className="result-title">
                <span className="result-icon">
                  {result.verdict === 'correct' ? '✓' : result.verdict === 'incorrect' ? '↗' : '?'}
                </span>
                <div>
                  <span className="result-label">
                    {result.verified
                      ? t.verified
                      : result.verdict === 'incorrect'
                        ? t.revisit
                        : t.inconclusive}
                  </span>
                  <h3>
                    {result.verdict === 'correct'
                      ? t.correct
                      : result.verdict === 'incorrect'
                        ? t.wrong
                        : t.unsure}
                  </h3>
                </div>
              </div>

              <p>
                <RichMathText text={result.explanation} />
              </p>

              {(mode === 'antiderivative' || (mode === 'derivative' && order === 1)) && (
                <div className="calculation">
                  <span>{mode === 'antiderivative' ? t.differentiateProposal : t.differentiateTask}</span>
                  {result.derivative ? (
                    <MathLine value={result.derivative} />
                  ) : (
                    <span>{t.mismatchCheck}</span>
                  )}
                </div>
              )}

              {(result.left_limit || result.right_limit) && (
                <div className="calculation">
                  <span>{t.oneSidedLimits}</span>
                  <span dir="ltr">
                    {t.leftLabel}: <MathLine value={result.left_limit ?? '—'} /> · {t.rightLabel}:{' '}
                    <MathLine value={result.right_limit ?? '—'} />
                  </span>
                </div>
              )}

              {result.critical_points && result.critical_points.length > 0 && (
                <div className="calculation">
                  <span>{t.stationaryList}</span>
                  <div className="cp-list">
                    {result.critical_points.map((pt, idx) => (
                      <span key={idx} className="cp-chip">
                        x = <MathLine value={pt.x} />, f(x) = <MathLine value={pt.value} /> (
                        {pt.classification === 'local_minimum'
                          ? t.localMin
                          : pt.classification === 'local_maximum'
                            ? t.localMax
                            : t.inconclusivePt}
                        )
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {result.expected && (
                <div className="calculation revealed-box">
                  <span>{t.revealedLabel}</span>
                  <MathLine value={result.expected} />
                </div>
              )}

              {!result.verified && result.hint && (
                <div className="hint">
                  <span className="hint-bulb">✳</span>
                  <div>
                    <b>{t.hint}</b>
                    <p>
                      <RichMathText text={result.hint} />
                    </p>
                  </div>
                </div>
              )}

              {!result.verified && !result.expected && (
                <div className="reveal-row">
                  <p className="next-action">{t.action}</p>
                  <button
                    type="button"
                    className="secondary-button"
                    disabled={loading}
                    onClick={() => void submitCheck(true)}
                  >
                    {t.revealSolution}
                  </button>
                </div>
              )}

              <div className="verification-proof">
                <span className="proof-pulse" /> {t.proof} <span>·</span>{' '}
                {result.expected && !result.verified ? t.answerShown : t.noAnswer}
              </div>

              <details>
                <summary>{t.limits}</summary>
                <p dir="auto">{result.domain ?? '—'}</p>
                {mode === 'antiderivative' && <p>{t.constantNote}</p>}
                {mode === 'definite_integral' && <p>{t.improperNote}</p>}
                {result.method && <p>{result.method}</p>}
              </details>
            </section>
          )}

          <div className="privacy-note">
            <span>◈</span> {t.privacy}
          </div>
          <div className="history-setting">
            <label>
              <input
                type="checkbox"
                checked={saveHistory}
                onChange={(e) => toggleHistory(e.target.checked)}
              />
              {t.historyOpt}
            </label>
          </div>
          {saveHistory && (
            <section className="history-panel">
              <h3>{t.history}</h3>
              {history.length ? (
                history
                  .slice()
                  .reverse()
                  .map((item, index) => (
                    <div className="history-item" key={`${item.time}-${index}`}>
                      <span>{item.verdict}</span>
                      <span>
                        <MathLine value={item.expression} />
                      </span>
                      <time>{item.time}</time>
                    </div>
                  ))
              ) : (
                <p>{t.noHistory}</p>
              )}
            </section>
          )}
        </section>
      )}

      <footer>
        <span>{t.footer}</span>
        <span>{t.footer2}</span>
      </footer>
    </main>
  );
}

createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
