# MathMentor AI

Public application: https://mathmentor.dz-hotels.com/ (`0.2.0-rc1`, deployed from private release `c4883fe1f9473d386c99bb4bf469117685af5f92`). Note: the live Fetch.ai uAgent runtime (`@mathmentor-ai`) still runs on the previous release (`5746582075ae3e353e0786a0c66bef2dd6bda31a`).

## Merry Shipmas 2026 contributions

During Merry Shipmas 2026, the application was expanded from a 2-mode calculus prototype into a full university mathematics workspace (`0.2.0-rc1`):

- **UI/UX & KaTeX (AGY.01):** inline KaTeX rendering in explanations/hints, quick-insert math palette, and Arabic RTL isolation.
- **Calculus & Analysis (AGY.02):** all 7 submodules exposed (derivatives order 1–8, antiderivatives, definite integrals, limits, continuity & extensions, Taylor polynomials 0–12, stationary points) with 3-level progressive hints and on-demand solution reveal.
- **Linear Algebra (AGY.03):** interactive `MatrixEditor` (1–8, rationals, keyboard navigation, paste), 12 matrix operations, REF/RREF steps, system classification & equivalent parametrization verification, and `<= 4×4` eigenvalues/diagonalizability.
- **Fourier & ODEs (AGY.04):** `abs(x)` parser support, 6 Fourier reference demos with `a0` vs `a0/2` and convergence/Gibbs rigor notes, and 6 ODE substitution verification demos with initial conditions.
- **Visualizations (AGY.05):** `MathPlot` V2 SVG plotter (graduated axes, zoom/pan/reset, hover coordinates, interactive legend, asymptote splitting, Riemann rectangles, 2D linear transform geometry) and Mathematical Laboratory.
- **Practice & Exam Center (AGY.06 & AGY.06.1):** **32 parametric exercise families (306 generatable variants)** reported by `GET /api/practice/catalog`, Practice Center, and hardened anonymous in-memory Exam Center (`/20`) with monotonic timing, isolated per-question grading, and provisional resume.
- **AI tools disclosure:** OpenAI Codex and Google Antigravity were used for engineering, testing, and documentation under builder supervision.

MathMentor AI (`0.2.0-rc1`) helps university students check mathematical work with a deterministic SymPy engine, progressive hints, interactive visualizations, and formative Practice & Exam workspaces. The browser workspace supports Mathematical Analysis (7 submodules), Linear Algebra (`MatrixEditor`, systems, eigenvalues <= 4×4), Fourier Analysis, ODE substitution verification, SVG Mathematical Laboratory, Practice Center (32 families), and Exam Center (/20) in EN/FR/Arabic RTL. The engine runs without an LLM or paid provider.

## Run locally

Requirements: Python 3.11+, Node.js 20+.

```powershell
uv sync --locked --extra dev --extra agent
uv run uvicorn mathmentor.api.main:app --app-dir backend --reload --port 8000
```

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://127.0.0.1:5173. The sample starts with the requested exercise, `x*exp(x^2)` and the incorrect proposal `exp(x^2)`. The initial result must identify that the derivative is `2*x*exp(x**2)`, show a progressive hint, and not reveal the antiderivative. Change the proposal to `1/2*exp(x^2)` and submit again to see symbolic verification succeed.

The API runs at http://127.0.0.1:8000/docs. Use `MATHMENTOR_API_TARGET=http://127.0.0.1:<port>` to point the Vite proxy at an isolated local API port during development. Set `PYTHONPATH=backend` when running tests directly with pytest.

## Supported expression grammar

One real variable `x`, integer/decimal constants, `pi`, `e`, `+ - * / ^`, and one-argument `exp`, `sin`, `cos`, `tan`, `log`, `sqrt`, `abs`. The ODE verifier has a separate bounded grammar for `x` and `y`. Python evaluation, attributes, unknown names, keywords, and variable exponents are rejected. Inputs, syntax trees, matrices, Fourier terms, Taylor degree, derivative order, and worker resources are bounded. Each API symbolic calculation runs in a worker process with OS memory/CPU limits and hard termination on timeout.

The Fetch.ai agent uses the same allow-listed grammar. Examples include `verify | x*exp(x^2) | 1/2*exp(x^2)` and `derivative | sin(x^2) | 2*x*cos(x^2)`. Supported rule-based prompt forms are available in English, French, and Modern Standard Arabic. Unsupported phrasing is rejected; no paid translation model is used. Incorrect derivative checks withhold the expected derivative.

## Modules

- `backend/mathmentor/math_engine`: allow-listed calculus, matrix, Fourier, and bounded ODE verification modules.
- `backend/mathmentor/pedagogy`: conservative error classification, 3-level progressive hints across disciplines, 32-family multidisciplinary bank (`multidisciplinary_bank.py`), and hardened anonymous in-memory exam sessions (`exam_sessions.py`).
- `backend/mathmentor/agent_adapter`: optional Fetch.ai Chat Protocol adapter and opt-in hashed telemetry.
- `frontend`: React, TypeScript, local KaTeX rendering, 7 Calculus submodules, `MatrixEditor`, Fourier & ODE workspaces, SVG `MathPlot` V2 Laboratory, Practice Center, Exam Center (/20), and opt-in on-device history in EN/FR/Arabic RTL.
- `tests`: deterministic mathematical references, API routes, parser safety, ODE/Fourier/matrix limits, worker timeouts, multilingual agent prompts, acknowledgement, and telemetry-default tests.

See [MATH-CAPABILITIES.md](MATH-CAPABILITIES.md), [CHANGELOG.md](CHANGELOG.md), [ARCHITECTURE.md](ARCHITECTURE.md), [COMPETITION.md](COMPETITION.md), [SECURITY.md](SECURITY.md), and [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
