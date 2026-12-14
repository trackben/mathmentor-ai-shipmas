export type Language = 'en' | 'fr' | 'ar';
export type CalculusMode =
  | 'derivative'
  | 'antiderivative'
  | 'definite_integral'
  | 'limit'
  | 'continuity'
  | 'taylor'
  | 'critical_points';

export type LimitDirection = 'both' | 'left' | 'right';

export interface DemoPreset {
  mode: CalculusMode;
  expression: string;
  order?: number;
  lower?: string;
  upper?: string;
  point?: string;
  direction?: LimitDirection;
  degree?: number;
  correctAnswer: string;
  incorrectAnswer: string;
}

export const DEMO_PRESETS: Record<CalculusMode, DemoPreset> = {
  derivative: {
    mode: 'derivative',
    expression: 'sin(x^2)',
    order: 2,
    correctAnswer: '2*cos(x^2) - 4*x^2*sin(x^2)',
    incorrectAnswer: '2*cos(x^2)',
  },
  antiderivative: {
    mode: 'antiderivative',
    expression: 'x*exp(x^2)',
    correctAnswer: 'exp(x^2)/2',
    incorrectAnswer: 'exp(x^2)',
  },
  definite_integral: {
    mode: 'definite_integral',
    expression: 'x^2',
    lower: '0',
    upper: '1',
    correctAnswer: '1/3',
    incorrectAnswer: '1/2',
  },
  limit: {
    mode: 'limit',
    expression: 'sin(x)/x',
    point: '0',
    direction: 'both',
    correctAnswer: '1',
    incorrectAnswer: '0',
  },
  continuity: {
    mode: 'continuity',
    expression: 'sin(x)/x',
    point: '0',
    correctAnswer: '1',
    incorrectAnswer: '0',
  },
  taylor: {
    mode: 'taylor',
    expression: 'exp(x)',
    point: '0',
    degree: 4,
    correctAnswer: '1 + x + x^2/2 + x^3/6 + x^4/24',
    incorrectAnswer: '1 + x + x^2/2 + x^3/3 + x^4/24',
  },
  critical_points: {
    mode: 'critical_points',
    expression: 'x^3 - 3*x',
    correctAnswer: '-1, 1',
    incorrectAnswer: '0, 1',
  },
};

export const MODE_LABELS: Record<Language, Record<CalculusMode, string>> = {
  en: {
    derivative: 'Derivatives',
    antiderivative: 'Antiderivatives',
    definite_integral: 'Definite integrals',
    limit: 'Limits',
    continuity: 'Continuity',
    taylor: 'Taylor series',
    critical_points: 'Stationary points',
  },
  fr: {
    derivative: 'Dérivées',
    antiderivative: 'Primitives',
    definite_integral: 'Intégrales définies',
    limit: 'Limites',
    continuity: 'Continuité',
    taylor: 'Taylor',
    critical_points: 'Points stationnaires',
  },
  ar: {
    derivative: 'المشتقات',
    antiderivative: 'الدوال الأصلية',
    definite_integral: 'التكامل المحدد',
    limit: 'النهايات',
    continuity: 'الاتصال',
    taylor: 'نشر تايلور',
    critical_points: 'النقاط الحرجة',
  },
};
