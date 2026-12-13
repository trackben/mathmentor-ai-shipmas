# MathMentor AI mathematical capabilities

This page separates working operations from experimental verification and planned topics. The machine-readable inventory is served at `GET /api/capabilities`.

## Implemented

### Calculus
- First and higher derivatives (order 1–8), antiderivative verification, exact definite integrals when SymPy can evaluate them, one/two-sided limits, continuity checks, Taylor polynomials (degree 0–12) and proposal verification, and finite-set stationary-point analysis.
- Symbolic verdicts distinguish correct, incorrect, and inconclusive. Expressions pass through an allow-listed parser and calculations run in a bounded worker.
- Real-domain reporting is deliberately partial. Source-level denominator exclusions are retained; logarithm, square-root, tangent and other domain conditions are not a complete general domain solver.

### Linear algebra
- Bounded matrix addition/multiplication, transpose, determinant, rank, inverse, eigenpairs, linear systems, and answer checks.
- Maximum 8×8; input values are finite and bounded. See `GET /api/capabilities` for current machine-readable limits.

### Fourier analysis
- Coefficients, coefficient verification, parity classification when decidable, canonical partial sums, and bounded numeric previews.
- Convention: `f(x) ~ a0/2 + sum(an*cos(n*x) + bn*sin(n*x))` on `[-pi, pi]`, with 1–20 harmonics. Coefficient equality alone does not assert convergence at discontinuities.

### Exercises and tutoring
- 120 distinct parameterized derivative/antiderivative items (40 per difficulty level); default generation returns 60 validated, seeded items with answers hidden.
- Three staged, conservative hints are implemented for supported calculus patterns. This is a starter bank, not coverage of all requested university subjects.

### Agent prompts and browser workspace
- Deterministic, rule-based supported agent prompts in English, French, and Modern Standard Arabic. Unsupported forms are rejected; this is not open-ended multilingual conversation.
- The browser workspace provides calculus verification/practice, EN/FR/Arabic presentation, RTL layout and opt-in on-device exercise history.
- The browser workspace does not yet expose the matrix, Fourier or ODE API operations as dedicated interactive tools.

## Experimental verification only

First-order `y'=f(x,y)` and constant-real-coefficient second-order linear ODE candidates can be checked by substitution, with optional initial conditions. There is no general ODE solver, and the current check is not a substitute for a proof that covers all possible solution-domain subtleties.

## Planned

Partial differential equations, probability, statistics, numerical analysis, complex analysis, topology, fractional calculus, and general symbolic ODE solving. These are not implemented capabilities.
