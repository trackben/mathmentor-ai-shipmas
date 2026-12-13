"""User-visible inventory; planned mathematics is never advertised as working."""

CAPABILITIES: dict[str, object] = {
    "calculus": {
        "status": "implemented",
        "features": [
            "first and higher derivatives (order <= 8)",
            "antiderivative verification on the common real domain",
            "exact definite integrals when SymPy can evaluate them",
            "two-sided and one-sided limits",
            "continuity checks with source-level denominator restrictions",
            "Taylor polynomials (degree <= 12) and proposal verification",
            "stationary-point analysis when the real derivative zero set is finite",
        ],
        "limits": [
            "single real variable x",
            "allow-listed expression grammar",
            "bounded worker time and memory",
        ],
    },
    "linear_algebra": {
        "status": "implemented",
        "features": [
            "matrix addition and multiplication",
            "transpose",
            "determinant",
            "rank",
            "inverse",
            "eigenpairs",
            "linear systems",
            "bounded answer checks",
        ],
        "limits": ["maximum 8 by 8", "finite entries with magnitude <= 10^12"],
    },
    "fourier_analysis": {
        "status": "implemented",
        "features": [
            "exact coefficients",
            "coefficient verification",
            "canonical partial sums",
            "bounded numerical preview points",
            "even/odd classification when decidable",
        ],
        "convention": "f(x) ~ a0/2 + sum(an*cos(n*x) + bn*sin(n*x)) on [-pi, pi]",
        "limits": [
            "1 to 20 harmonics",
            "series convergence at discontinuities is not inferred from coefficient equality",
        ],
    },
    "ordinary_differential_equations": {
        "status": "experimental_verification_only",
        "features": [
            "verify y'=f(x,y) by substitution",
            "verify a*y''+b*y'+c*y=g(x) for constant real coefficients",
            "check y or y' initial conditions",
        ],
        "limits": [
            "no general ODE solver",
            "one-variable allow-list",
            "initial conditions are optional and explicitly reported",
        ],
    },
    "pedagogy": {
        "status": "implemented",
        "features": [
            "evidence-first verdicts",
            "three hint levels",
            "conservative error categories",
            "answer hidden by default",
        ],
    },
    "exercise_generation": {
        "status": "implemented",
        "features": [
            "seeded calculus exercise catalog",
            "60 default validated items across three levels",
            "answers hidden by default",
        ],
    },
    "agent_languages": {
        "status": "implemented_for_supported_prompts",
        "features": ["English", "French", "Modern Standard Arabic"],
        "limits": [
            "rule-based extraction; unsupported phrasing is rejected",
            "no paid language model",
        ],
    },
    "planned": [
        "partial differential equations",
        "probability",
        "statistics",
        "numerical analysis",
        "complex analysis",
        "topology",
        "fractional calculus",
        "general symbolic ODE solving",
    ],
}
