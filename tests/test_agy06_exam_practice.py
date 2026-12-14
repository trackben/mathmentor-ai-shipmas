"""Scientific, pedagogical, and security tests for AGY.06 Practice & Exam Center."""

import time

from fastapi.testclient import TestClient
from mathmentor.api.main import app
from mathmentor.pedagogy.exam_sessions import _SESSIONS
from mathmentor.pedagogy.multidisciplinary_bank import (
    EXERCISE_FAMILIES,
    _build_exercise,
    verify_exercise_reference,
)

client = TestClient(app)


def test_all_32_families_pass_symbolic_reference_validation():
    assert len(EXERCISE_FAMILIES) >= 30
    for spec in EXERCISE_FAMILIES:
        ex = _build_exercise(spec, 0)
        assert verify_exercise_reference(ex) is True, f"Reference failed for {spec.family_id}"


def test_practice_catalog_generation_and_hidden_answers():
    cat = client.get("/api/practice/catalog")
    assert cat.status_code == 200
    assert cat.json()["family_count"] >= 30

    g1 = client.post("/api/practice/generate", json={"seed": 42, "count": 5}).json()
    g2 = client.post("/api/practice/generate", json={"seed": 42, "count": 5}).json()
    g3 = client.post("/api/practice/generate", json={"seed": 99, "count": 5}).json()
    assert [e["id"] for e in g1["exercises"]] == [e["id"] for e in g2["exercises"]]
    assert [e["id"] for e in g1["exercises"]] != [e["id"] for e in g3["exercises"]]
    for ex in g1["exercises"]:
        assert "expected_answer" not in ex
        assert "solution" not in ex


def test_practice_verify_equivalent_and_3_hints_and_malicious_input():
    # Verify equivalent answer for antiderivative
    ok = client.post(
        "/api/practice/verify",
        json={"exercise_id": "calc_anti_power-01", "proposed": "x^2 + 5 - 5"},
    )
    assert ok.status_code == 200
    assert ok.json()["verified"] is True

    # Verify equivalent parametrization for la_sys_inf-01 (x1 = 1 - 2*s, x2 = s)
    sys_ok = client.post(
        "/api/practice/verify",
        json={"exercise_id": "la_sys_inf-01", "proposed": "1 - 2*s, s"},
    )
    assert sys_ok.status_code == 200
    assert sys_ok.json()["verified"] is True

    # 3 distinct hints & hidden solution on wrong answer
    hints = set()
    for lvl in (1, 2, 3):
        bad = client.post(
            "/api/practice/verify",
            json={"exercise_id": "calc_deriv_power-01", "proposed": "x", "hint_level": lvl},
        ).json()
        assert bad["verified"] is False
        assert bad["expected"] is None
        hints.add(bad["hint"])
    assert len(hints) == 3

    # Malicious input rejected
    mal = client.post(
        "/api/practice/verify",
        json={"exercise_id": "calc_deriv_power-01", "proposed": "__import__('os').system('id')"},
    )
    assert mal.status_code == 422


def test_exam_session_no_leak_no_duplicates_grading_idempotency_and_timeout():
    start = client.post(
        "/api/exam/start",
        json={"count": 10, "duration_minutes": 10, "seed": 20261214},
    )
    assert start.status_code == 200
    data = start.json()
    q_ids = [q["id"] for q in data["questions"]]
    assert len(q_ids) == 10
    assert len(set(q_ids)) == 10
    for q in data["questions"]:
        assert "expected_answer" not in q
        assert "solution" not in q
        assert "hints" not in q

    # Submit partial answers
    sub1 = client.post(
        "/api/exam/submit",
        json={"session_id": data["session_id"], "answers": {q_ids[0]: "wrong_expr"}},
    )
    assert sub1.status_code == 200
    rep1 = sub1.json()
    assert rep1["already_submitted"] is False
    assert 0.0 <= rep1["score_on_20"] <= 20.0
    assert rep1["counts"]["unanswered"] == 9

    # Repeated submission cannot retroactively change answers
    sub2 = client.post(
        "/api/exam/submit",
        json={"session_id": data["session_id"], "answers": {}},
    )
    assert sub2.status_code == 200
    assert sub2.json()["already_submitted"] is True

    # Timeout check within grace window -> accepted with timed_out=True
    start2 = client.post("/api/exam/start", json={"count": 5, "duration_minutes": 1}).json()
    _SESSIONS[start2["session_id"]].expires_at = time.monotonic() - 1.0
    sub_to = client.post(
        "/api/exam/submit",
        json={"session_id": start2["session_id"], "answers": {}},
    ).json()
    assert sub_to["timed_out"] is True
