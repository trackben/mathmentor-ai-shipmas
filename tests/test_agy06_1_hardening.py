"""Hardening tests for AGY.06.1 exam sessions, concurrency, isolation, and 20-question exams."""

from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
from mathmentor.api.main import app
from mathmentor.math_engine.isolated import CalculationTimeout
from mathmentor.pedagogy import exam_sessions
from mathmentor.pedagogy.exam_sessions import _SESSIONS, MAX_ACTIVE_SESSIONS, SESSION_TTL_SECONDS

client = TestClient(app)


def test_late_submission_past_grace_is_rejected_409():
    _SESSIONS.clear()
    start = client.post("/api/exam/start", json={"count": 5, "duration_minutes": 1}).json()
    sid = start["session_id"]
    _SESSIONS[sid].expires_at = time.monotonic() - 30.0

    late = client.post("/api/exam/submit", json={"session_id": sid, "answers": {}})
    assert late.status_code == 409


def test_ttl_expiration_on_submit_and_status():
    _SESSIONS.clear()
    start = client.post("/api/exam/start", json={"count": 5, "duration_minutes": 10}).json()
    sid = start["session_id"]
    _SESSIONS[sid].created_at = time.monotonic() - (SESSION_TTL_SECONDS + 10.0)

    sub = client.post("/api/exam/submit", json={"session_id": sid, "answers": {}})
    assert sub.status_code == 410
    assert sid not in _SESSIONS

    status = client.get(f"/api/exam/{sid}/status")
    assert status.status_code == 404


def test_capacity_limit_protects_active_sessions_and_returns_503():
    _SESSIONS.clear()
    try:
        for i in range(MAX_ACTIVE_SESSIONS):
            res = client.post("/api/exam/start", json={"count": 5, "seed": i + 1})
            assert res.status_code == 200
        overflow = client.post("/api/exam/start", json={"count": 5, "seed": 9999})
        assert overflow.status_code == 503
        assert len(_SESSIONS) == MAX_ACTIVE_SESSIONS
    finally:
        _SESSIONS.clear()


def test_concurrent_submissions_are_atomic_and_freeze_first_answers():
    _SESSIONS.clear()
    start = client.post("/api/exam/start", json={"count": 5, "seed": 1234}).json()
    sid = start["session_id"]
    q0 = start["questions"][0]["id"]

    # Direct concurrent calls to submit_exam_session test per-session lock atomicity
    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(exam_sessions.submit_exam_session, sid, {q0: "x"})
        f2 = pool.submit(exam_sessions.submit_exam_session, sid, {q0: "y"})
        rep1, rep2 = f1.result(), f2.result()

    assert rep1["items"][0]["submitted"] == rep2["items"][0]["submitted"]

    # Subsequent HTTP submit cannot alter frozen answers
    r_after = client.post("/api/exam/submit", json={"session_id": sid, "answers": {q0: "z"}})
    assert r_after.status_code == 200
    assert r_after.json()["already_submitted"] is True
    assert r_after.json()["items"][0]["submitted"] == rep1["items"][0]["submitted"]


def test_provisional_resume_reevaluates_only_failed_items_without_changing_frozen(monkeypatch):
    _SESSIONS.clear()
    start = client.post("/api/exam/start", json={"count": 5, "seed": 77}).json()
    sid = start["session_id"]
    q0 = start["questions"][0]["id"]

    real_run = exam_sessions.run_isolated
    calls = {"count": 0}

    def flaky_isolated(fn, args, timeout=3.0):
        calls["count"] += 1
        if args[0] == q0 and calls["count"] == 1:
            raise CalculationTimeout("Simulated timeout")
        return real_run(fn, args, timeout=timeout)

    monkeypatch.setattr(exam_sessions, "run_isolated", flaky_isolated)
    first = client.post("/api/exam/submit", json={"session_id": sid, "answers": {q0: "wrong"}})
    assert first.status_code == 200
    d1 = first.json()
    assert d1["provisional"] is True
    assert d1["counts"]["evaluation_error"] == 1

    # Resume with different answers in payload -> frozen answers MUST NOT change!
    resumed = client.post("/api/exam/submit", json={"session_id": sid, "answers": {q0: "changed"}})
    assert resumed.status_code == 200
    d2 = resumed.json()
    assert d2["provisional"] is False
    assert d2["counts"]["evaluation_error"] == 0
    assert d2["items"][0]["submitted"] == "wrong"


def test_full_20_question_exam_flow():
    _SESSIONS.clear()
    start = client.post("/api/exam/start", json={"count": 20, "duration_minutes": 30, "seed": 555})
    assert start.status_code == 200
    data = start.json()
    assert len(data["questions"]) == 20

    status = client.get(f"/api/exam/{data['session_id']}/status")
    assert status.status_code == 200
    assert status.json()["submitted"] is False

    sub = client.post("/api/exam/submit", json={"session_id": data["session_id"], "answers": {}})
    assert sub.status_code == 200
    rep = sub.json()
    assert rep["counts"]["unanswered"] == 20
    assert rep["score_on_20"] == 0.0
    assert rep["provisional"] is False
