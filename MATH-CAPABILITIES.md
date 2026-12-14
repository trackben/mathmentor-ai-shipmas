# MathMentor AI mathematical capabilities

This page separates working operations from experimental verification and planned topics. The machine-readable inventory is served at `GET /api/capabilities`.

## Implemented

### Calculus
- First and higher derivatives (order 1–8), antiderivative verification, exact definite integrals when SymPy can evaluate them, one/two-sided limits, continuity checks, Taylor polynomials (degree 0–12) and proposal verification, and finite-set stationary-point analysis.
- Symbolic verdicts distinguish correct, incorrect, and inconclusive. Expressions pass through an allow-listed parser and calculations run in a bounded worker.
- Real-domain reporting is deliberately partial. Source-level denominator exclusions are retained; logarithm, square-root, tangent and other domain conditions are not a complete general domain solver.

### Linear algebra
- Bounded matrix addition, subtraction, multiplication, scalar multiplication, transpose, determinant, rank, inverse, REF, Gauss-Jordan RREF with elementary steps, eigenpairs & diagonalizability (`<= 4×4`, explicit real/complex field), linear systems (`unique_solution`, `inconsistent`, `infinite_solutions` with equivalent parametrization check), and exact rational answer checks.
- Maximum 8×8 (4×4 for eigenvalues); input values are finite and bounded. See `GET /api/capabilities` for current machine-readable limits.

### Fourier analysis
- Coefficients, coefficient verification, parity classification when decidable, canonical partial sums, and bounded numeric previews.
- Convention: `f(x) ~ a0/2 + sum(an*cos(n*x) + bn*sin(n*x))` on `[-pi, pi]`, with 1–20 harmonics. Coefficient equality alone does not assert convergence at discontinuities.

### Exercises, Practice Center & Exam Center
- 32 parametric exercise families (306 generatable variants) across Calculus, Linear Algebra, Fourier, and ODEs, plus the 120-item starter bank (`/api/exercises/generate`).
- Three staged, conservative hints are implemented across Calculus, Linear Algebra, Fourier, and ODE verification; solutions stay hidden until explicitly requested.
- Formative Exam Center (`/api/exam/start`, `/api/exam/submit`, `/api/exam/{id}/status`) with anonymous temporary in-memory sessions (max 64 active, 2h monotonic TTL, server-side timer, isolated grading, provisional resume on technical errors, /20 scoring). This is a self-assessment tool, not an anti-cheat proctored exam.

### Agent prompts and browser workspace
- Deterministic, rule-based supported agent prompts in English, French, and Modern Standard Arabic. Unsupported forms are rejected; this is not open-ended multilingual conversation.
- The browser workspace exposes all 7 Calculus submodules, interactive `MatrixEditor` Linear Algebra, Fourier (`[-pi, pi]` + Gibbs SVG plot), experimental ODE substitution verification, SVG Mathematical Laboratory (`MathPlot` V2), Practice Center, and Exam Center in EN/FR/Arabic RTL.

## Experimental verification only

First-order `y'=f(x,y)` and constant-real-coefficient second-order linear ODE candidates can be checked by substitution, with optional initial conditions. There is no general ODE solver, and the current check is not a substitute for a proof that covers all possible solution-domain subtleties.

## Planned

Partial differential equations, probability, statistics, numerical analysis, complex analysis, topology, fractional calculus, and general symbolic ODE solving. These are not implemented capabilities.
