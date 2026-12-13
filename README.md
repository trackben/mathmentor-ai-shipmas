# MathMentor AI

**Learn. Verify. Understand.**

MathMentor helps university students understand mathematical mistakes through deterministic symbolic checks and progressive hints. The core works without an LLM or paid API.

The browser supports calculus practice in English, French and Arabic. The API additionally supports bounded matrix and Fourier operations, limits, continuity, Taylor polynomials and stationary points. ODE candidate verification is experimental; there is no general ODE solver. See [MATH-CAPABILITIES.md](MATH-CAPABILITIES.md) for detailed limitations.

The optional Fetch.ai uAgents adapter implements Chat Protocol, sends an acknowledgement before computation and uses bounded workers. Natural-language prompts are rule-based, not unrestricted conversation. The intended [ASI:One agent](https://asi1.ai/ai/mathmentor-ai) and [public application](https://mathmentor.dz-hotels.com/) have not been independently verified from an outside network during this export. Telemetry is disabled by default.

## Run locally

Install Python 3.11+, uv, Node.js and npm. In this directory run:

```sh
uv sync --locked --extra dev --extra agent
uv run uvicorn mathmentor.api.main:app --host 127.0.0.1 --port 8000
```

In another terminal run `cd frontend`, `npm ci`, and `npm run dev`. Open the local Vite URL. API documentation is at `http://127.0.0.1:8000/docs`. The optional agent needs separate private configuration; do not reuse a registered production identity.

For a deployment, build the frontend with `npm run build`, serve its `dist` directory through a TLS-enabled web server, and route `/api/` to a separately managed API process. Add request-size and rate limits, resource isolation and monitoring appropriate to the host. Configure origins and credentials for your own environment; do not expose a development server directly.

## Demonstration

For antiderivative verification enter `x*exp(x^2)` and propose `exp(x^2)`. The result should be incorrect with evidence and a hint while the answer remains hidden. Replace the proposal with `exp(x^2)/2` for a correct verdict. The API accepts JSON fields `integrand` and `proposed` at `POST /api/calculus/verify-antiderivative`.

## Validation

Run `uv run --locked --extra dev --extra agent pytest` and `uv run --locked --extra dev --extra agent ruff check .`. In `frontend`, run `npm test` and `npm run build`.

## Scientific limits and roadmap

Symbolic equivalence can be inconclusive. Domain reporting is partial, computation is bounded, Fourier coefficient agreement does not guarantee pointwise convergence, and experimental ODE checks do not establish all domain conditions. Future work includes better domain reasoning, more exercises and dedicated matrix and Fourier browser tools.

## Prior work and tools

This export derives from an existing MathMentor codebase. Repository history records deterministic tutoring, derivative verification, expanded mathematics and API protection on 12 December 2026. Export preparation used OpenAI Codex on 13 December 2026. The builder must confirm any additional AI tools and event-specific contributions. See [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md). No project licence has been selected.
