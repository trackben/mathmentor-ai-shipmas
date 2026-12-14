# Changelog

## 0.2.0-rc1 (2026-12-14)

### Added
- **AGY.01 — UI/UX Polish:** KaTeX inline rendering in explanations/hints (`RichMathText`), quick-insert math palette, stale-result reset, and Arabic RTL `<bdi>` isolation.
- **AGY.02 — University Calculus Workspace:** All 7 submodules (Derivatives 1–8, Antiderivatives, Definite Integrals, Limits, Continuity & extensions, Taylor 0–12, Stationary Points) with 3-level hints and on-demand solution reveal.
- **AGY.03 — University Linear Algebra:** Interactive `MatrixEditor` (1–8, fractions, keyboard navigation, paste, KaTeX preview), subtraction, scalar multiplication, REF/RREF steps, system classification (`unique`, `inconsistent`, `infinite` equivalent parametrizations), and `<= 4×4` eigenvalues/diagonalizability.
- **AGY.04 — Fourier & ODEs:** `abs(x)` parser support, 6 Fourier reference demos with `a0` vs `a0/2` and convergence/Gibbs rigor notes, 6 ODE substitution demos with IC verification and 3-level hints.
- **AGY.05 — Interactive Mathematical Visualizations:** `MathPlot` V2 SVG plotter (graduated axes, zoom/pan/reset, hover coords, interactive legend, asymptote splitting, Riemann rectangles, 2D linear transform vectors/polygons) and Mathematical Laboratory.
- **AGY.06 — Practice Center & Exam Center:** 32 parametric exercise families (308 variants), Practice Center with `MatrixEditor`, and Exam Center (/20) with server-side sessions and opt-in local history.
- **AGY.06.1 — Exam Hardening:** Monotonic clock timing, strict TTL & capacity protection (HTTP 410 / 409 / 503), atomic concurrent submissions with frozen answers, isolated per-question grading (`run_isolated`) with provisional resume on technical errors, and 20-question exam qualification.
