"""Scientific and pedagogical tests for AGY.04 Fourier Analysis and ODEs."""

from fastapi.testclient import TestClient
from mathmentor.api.main import app

client = TestClient(app)


def test_six_reference_fourier_functions():
    # 1. f(x) = 1 -> a0=2, constant_term=1, even
    f1 = client.post("/api/fourier/coefficients", json={"expression": "1", "terms": 2}).json()
    assert f1["a0"] == "2"
    assert f1["constant_term"] == "1"
    assert f1["parity"] == "even"

    # 2. f(x) = sin(x) -> b1=1, odd
    f2 = client.post("/api/fourier/coefficients", json={"expression": "sin(x)", "terms": 2}).json()
    assert f2["a0"] == "0"
    assert f2["bn"] == ["1", "0"]
    assert f2["parity"] == "odd"

    # 3. f(x) = cos(x) -> a1=1, even
    f3 = client.post("/api/fourier/coefficients", json={"expression": "cos(x)", "terms": 2}).json()
    assert f3["an"] == ["1", "0"]
    assert f3["parity"] == "even"

    # 4. f(x) = x -> bn = [2, -1, 2/3], odd
    f4 = client.post("/api/fourier/series", json={"expression": "x", "terms": 3, "samples": 21})
    assert f4.status_code == 200
    assert f4.json()["bn"] == ["2", "-1", "2/3"]

    # 5. f(x) = x^2 -> even, a0 = 2*pi^2/3
    f5 = client.post("/api/fourier/coefficients", json={"expression": "x^2", "terms": 2}).json()
    assert f5["parity"] == "even"
    assert f5["a0"] == "2*pi**2/3"

    # 6. f(x) = abs(x) -> even, a0 = pi, a1 = -4/pi
    f6 = client.post("/api/fourier/coefficients", json={"expression": "abs(x)", "terms": 2}).json()
    assert f6["parity"] == "even"
    assert f6["a0"] == "pi"
    assert f6["an"][0] == "-4/pi"


def test_fourier_verification_hidden_solution_and_three_hints():
    hints = set()
    for lvl in (1, 2, 3):
        res = client.post(
            "/api/fourier/verify-series",
            json={
                "expression": "x",
                "a0": "0",
                "an": ["0", "0"],
                "bn": ["1", "1"],
                "language": "fr",
                "hint_level": lvl,
                "reveal_answer": False,
            },
        )
        assert res.status_code == 200
        data = res.json()
        assert data["verified"] is False
        assert data["expected"] is None
        hints.add(data["hint"])
    assert len(hints) == 3

    revealed = client.post(
        "/api/fourier/verify-series",
        json={
            "expression": "x",
            "a0": "0",
            "an": ["0", "0"],
            "bn": ["1", "1"],
            "reveal_answer": True,
        },
    ).json()
    assert revealed["expected"]["bn"] == ["2", "-1"]


def test_six_ode_demonstrations_and_ic_distinction():
    # 1. y' = y, y = exp(x), y(0) = 1
    r1 = client.post(
        "/api/ode/verify-first-order",
        json={
            "rhs": "y",
            "proposed": "exp(x)",
            "initial_conditions": [{"point": "0", "value": "1", "order": 0}],
        },
    ).json()
    assert r1["verified"] is True
    assert r1["residual"] == "0"

    # Correct ODE but failed IC
    r1_ic_fail = client.post(
        "/api/ode/verify-first-order",
        json={
            "rhs": "y",
            "proposed": "2*exp(x)",
            "initial_conditions": [{"point": "0", "value": "1", "order": 0}],
            "language": "fr",
            "hint_level": 2,
        },
    ).json()
    assert r1_ic_fail["verified"] is False
    assert r1_ic_fail["residual"] == "0"
    assert r1_ic_fail["hint"]

    # 2. y' + 2y = 0 -> y' = -2*y
    r2 = client.post(
        "/api/ode/verify-first-order",
        json={"rhs": "-2*y", "proposed": "exp(-2*x)"},
    ).json()
    assert r2["verified"] is True

    # 3. y' + y = x -> y' = x - y
    r3 = client.post(
        "/api/ode/verify-first-order",
        json={"rhs": "x - y", "proposed": "x - 1 + exp(-x)"},
    ).json()
    assert r3["verified"] is True

    # 4. y'' + y = 0
    r4 = client.post(
        "/api/ode/verify-constant-coefficients",
        json={"a": "1", "b": "0", "c": "1", "forcing": "0", "proposed": "cos(x)"},
    ).json()
    assert r4["verified"] is True

    # 5. y'' - 3y' + 2y = 0
    r5 = client.post(
        "/api/ode/verify-constant-coefficients",
        json={"a": "1", "b": "-3", "c": "2", "forcing": "0", "proposed": "exp(x) + exp(2*x)"},
    ).json()
    assert r5["verified"] is True

    # 6. y'' + y = cos(x)
    r6 = client.post(
        "/api/ode/verify-constant-coefficients",
        json={"a": "1", "b": "0", "c": "1", "forcing": "cos(x)", "proposed": "x*sin(x)/2"},
    ).json()
    assert r6["verified"] is True


def test_fourier_and_ode_security_and_limits():
    bad_fourier = client.post(
        "/api/fourier/coefficients",
        json={"expression": "__import__('os').system('id')", "terms": 2},
    )
    assert bad_fourier.status_code == 422

    too_many_terms = client.post(
        "/api/fourier/coefficients",
        json={"expression": "x", "terms": 25},
    )
    assert too_many_terms.status_code == 422

    bad_ode = client.post(
        "/api/ode/verify-first-order",
        json={"rhs": "__import__('os')", "proposed": "exp(x)"},
    )
    assert bad_ode.status_code == 422
