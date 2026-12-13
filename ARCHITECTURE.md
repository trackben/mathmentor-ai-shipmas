# Architecture

The React/TypeScript browser calls a FastAPI service. Requests are bounded and symbolic work runs in a separate, time-limited worker. An allow-listed AST parser produces SymPy expressions. Verification distinguishes correct, incorrect and inconclusive outcomes and reports supported domains. The pedagogy layer provides staged hints and seeded exercises with answers hidden by default.

The optional Fetch.ai uAgents Chat Protocol adapter acknowledges before specialist computation and returns structured fallback replies. Optional telemetry hashes a sender locally and is disabled by default. The deterministic core does not require an LLM or the agent. Public deployments need independently configured TLS, rate limits, isolation and monitoring.
