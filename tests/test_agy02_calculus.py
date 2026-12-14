"""Tests for AGY.02 extended calculus verification, progressive hints, and rigor."""

from fastapi.testclient import TestClient
from mathmentor.api.main import app

client = TestClient(app)


def test_higher_derivative_demo_correct_incorrect_and_hints():
    wrong = client.post(
        "/api/calculus/higher-derivative",
        json={
            "expression": "sin(x^2)",
            "order": 2,
            "proposed": "2*cos(x^2)",
            "language": "fr",
            "hint_level": 1,
        },
    )
    assert wrong.status_code == 200
    data_wrong = wrong.json()
    assert data_wrong["verdict"] == "incorrect"
    assert data_wrong["expected"] is None
    h1 = data_wrong["hint"]

    h2 = client.post(
        "/api/calculus/higher-derivative",
        json={
            "expression": "sin(x^2)",
            "order": 2,
            "proposed": "2*cos(x^2)",
            "language": "fr",
            "hint_level": 2,
        },
    ).json()["hint"]
    h3 = client.post(
        "/api/calculus/higher-derivative",
        json={
            "expression": "sin(x^2)",
            "order": 2,
            "proposed": "2*cos(x^2)",
            "language": "fr",
            "hint_level": 3,
            "reveal_answer": True,
        },
    ).json()
    assert len({h1, h2, h3["hint"]}) == 3
    assert h3["expected"] is not None

    right = client.post(
        "/api/calculus/higher-derivative",
        json={
            "expression": "sin(x^2)",
            "order": 2,
            "proposed": "2*cos(x^2) - 4*x^2*sin(x^2)",
        },
    )
    assert right.status_code == 200
    assert right.json()["verdict"] == "correct"


def test_definite_integral_demo_and_divergent_rejection():
    wrong = client.post(
        "/api/calculus/definite-integral",
        json={"expression": "x^2", "lower": "0", "upper": "1", "proposed": "1/2", "hint_level": 1},
    )
    assert wrong.status_code == 200
    assert wrong.json()["verdict"] == "incorrect"
    assert wrong.json()["expected"] is None

    right = client.post(
        "/api/calculus/definite-integral",
        json={"expression": "x^2", "lower": "0", "upper": "1", "proposed": "1/3"},
    )
    assert right.status_code == 200
    assert right.json()["verdict"] == "correct"

    divergent = client.post(
        "/api/calculus/definite-integral",
        json={"expression": "1/x^2", "lower": "-1", "upper": "1", "proposed": "0"},
    )
    assert divergent.status_code == 422


def test_limit_and_continuity_extension_demos():
    lim_ok = client.post(
        "/api/calculus/limit",
        json={"expression": "sin(x)/x", "point": "0", "direction": "both", "proposed": "1"},
    )
    assert lim_ok.status_code == 200
    assert lim_ok.json()["verdict"] == "correct"

    lim_dne = client.post(
        "/api/calculus/limit",
        json={"expression": "1/x", "point": "0", "direction": "both", "proposed": "DNE"},
    )
    assert lim_dne.status_code == 200
    assert lim_dne.json()["verdict"] == "correct"

    cont_wrong = client.post(
        "/api/calculus/continuity",
        json={"expression": "sin(x)/x", "point": "0", "extension_value": "0", "language": "ar"},
    )
    assert cont_wrong.status_code == 200
    assert cont_wrong.json()["verdict"] == "incorrect"
    assert cont_wrong.json()["expected"] is None

    cont_ok = client.post(
        "/api/calculus/continuity",
        json={"expression": "sin(x)/x", "point": "0", "extension_value": "1"},
    )
    assert cont_ok.status_code == 200
    assert cont_ok.json()["verdict"] == "correct"


def test_taylor_and_critical_points_demos_and_inconclusive():
    taylor_wrong = client.post(
        "/api/calculus/taylor",
        json={
            "expression": "exp(x)",
            "point": "0",
            "degree": 4,
            "proposed": "1 + x + x^2/2 + x^3/3 + x^4/24",
            "hint_level": 2,
        },
    )
    assert taylor_wrong.status_code == 200
    assert taylor_wrong.json()["verdict"] == "incorrect"
    assert taylor_wrong.json()["expected"] is None

    taylor_ok = client.post(
        "/api/calculus/taylor",
        json={
            "expression": "exp(x)",
            "point": "0",
            "degree": 4,
            "proposed": "1 + x + x^2/2 + x^3/6 + x^4/24",
        },
    )
    assert taylor_ok.status_code == 200
    assert taylor_ok.json()["verdict"] == "correct"

    cp_wrong = client.post(
        "/api/calculus/critical-points",
        json={"expression": "x^3 - 3*x", "proposed": "0, 1"},
    )
    assert cp_wrong.status_code == 200
    assert cp_wrong.json()["verdict"] == "incorrect"
    assert cp_wrong.json()["expected"] is None

    cp_ok = client.post(
        "/api/calculus/critical-points",
        json={"expression": "x^3 - 3*x", "proposed": "-1, 1"},
    )
    assert cp_ok.status_code == 200
    assert cp_ok.json()["verdict"] == "correct"
    assert len(cp_ok.json()["critical_points"]) == 2

    cp_inc = client.post(
        "/api/calculus/critical-points",
        json={"expression": "sin(x)", "proposed": "0"},
    )
    assert cp_inc.status_code == 200
    assert cp_inc.json()["verdict"] == "inconclusive"

    bad_input = client.post(
        "/api/calculus/critical-points",
        json={"expression": "import os", "proposed": "0"},
    )
    assert bad_input.status_code == 422
