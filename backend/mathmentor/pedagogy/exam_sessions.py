"""Hardened temporary in-memory anonymous exam sessions with monotonic timing and isolated grading."""

from __future__ import annotations

import secrets
import threading
import time
from dataclasses import dataclass, field

from mathmentor.math_engine.isolated import (
    CalculationTimeout,
    WorkerFailure,
    WorkerResourceError,
    run_isolated,
)
from mathmentor.math_engine.parser import ExpressionError
from mathmentor.pedagogy.multidisciplinary_bank import (
    CatalogExercise,
    Difficulty,
    Discipline,
    Language,
    generate_practice_exercises,
    verify_catalog_submission,
)

MAX_ACTIVE_SESSIONS = 64
SESSION_TTL_SECONDS = 7200.0  # 2 hours (monotonic)
AUTO_SUBMIT_GRACE_SECONDS = 5.0
PER_QUESTION_TIMEOUT_SECONDS = 3.0
MAX_GRADING_BUDGET_SECONDS = 25.0


class ExamNotFoundError(ValueError):
    """Raised when an exam session ID does not exist."""


class ExamSessionExpiredError(ValueError):
    """Raised when an exam session exceeded its server-side TTL."""


class ExamTimeExpiredError(ValueError):
    """Raised when a late submission arrives past the exam time limit + grace period."""


class ExamCapacityError(RuntimeError):
    """Raised when active un-expired sessions reach MAX_ACTIVE_SESSIONS."""


@dataclass
class ExamSession:
    session_id: str
    seed: int
    discipline: Discipline | None
    difficulty: Difficulty | None
    questions: list[CatalogExercise]
    created_at: float
    duration_seconds: int | None
    expires_at: float | None
    lock: threading.Lock = field(default_factory=threading.Lock)
    frozen_answers: dict[str, object] | None = field(default=None)
    frozen_elapsed_seconds: int | None = field(default=None)
    frozen_timed_out: bool = field(default=False)
    item_results: dict[str, dict[str, object]] = field(default_factory=dict)
    submitted_report: dict[str, object] | None = field(default=None)


_SESSIONS: dict[str, ExamSession] = {}
_SESSIONS_LOCK = threading.Lock()


def _prune_expired_sessions(now_mono: float) -> None:
    """Remove only TTL-expired sessions; never evict active un-expired sessions."""
    expired = [
        sid
        for sid, sess in _SESSIONS.items()
        if now_mono - sess.created_at > SESSION_TTL_SECONDS
    ]
    for sid in expired:
        _SESSIONS.pop(sid, None)


def _grade_single_item(
    q_id: str, raw_ans: object, language: Language
) -> dict[str, object]:
    """Worker entrypoint executed inside run_isolated."""
    return verify_catalog_submission(
        q_id, raw_ans, language=language, hint_level=1, reveal_answer=True
    )


def create_exam_session(
    *,
    discipline: Discipline | None = None,
    count: int = 10,
    difficulty: Difficulty | None = None,
    duration_minutes: int | None = 20,
    seed: int | None = None,
) -> dict[str, object]:
    if count not in {5, 10, 15, 20}:
        raise ValueError("Exam question count must be 5, 10, 15, or 20.")
    if duration_minutes is not None and not 1 <= duration_minutes <= 120:
        raise ValueError("Duration must be between 1 and 120 minutes, or unlimited.")

    now_mono = time.monotonic()
    with _SESSIONS_LOCK:
        _prune_expired_sessions(now_mono)
        if len(_SESSIONS) >= MAX_ACTIVE_SESSIONS:
            raise ExamCapacityError(
                "Maximum active exam sessions reached; please retry shortly."
            )

        used_seed = seed if seed is not None else secrets.randbelow(2**31 - 1)
        questions = generate_practice_exercises(
            discipline=discipline,
            difficulty=difficulty,
            count=count,
            seed=used_seed,
        )
        session_id = secrets.token_urlsafe(16)
        duration_seconds = duration_minutes * 60 if duration_minutes is not None else None
        expires_at = now_mono + duration_seconds if duration_seconds is not None else None

        session = ExamSession(
            session_id=session_id,
            seed=used_seed,
            discipline=discipline,
            difficulty=difficulty,
            questions=questions,
            created_at=now_mono,
            duration_seconds=duration_seconds,
            expires_at=expires_at,
        )
        _SESSIONS[session_id] = session

    return {
        "session_id": session_id,
        "seed": used_seed,
        "count": len(questions),
        "duration_seconds": duration_seconds,
        "total_scale": 20.0,
        "questions": [q.public_dict(include_hints=False) for q in questions],
    }


def get_exam_session_status(session_id: str) -> dict[str, object]:
    now_mono = time.monotonic()
    with _SESSIONS_LOCK:
        _prune_expired_sessions(now_mono)
        session = _SESSIONS.get(session_id)
        if session is None:
            raise ExamNotFoundError("Exam session not found or TTL expired.")
    remaining = (
        max(0, round(session.expires_at - now_mono))
        if session.expires_at is not None
        else None
    )
    return {
        "session_id": session.session_id,
        "count": len(session.questions),
        "duration_seconds": session.duration_seconds,
        "remaining_seconds": remaining,
        "submitted": session.submitted_report is not None,
        "provisional": bool(
            session.submitted_report and session.submitted_report.get("provisional")
        ),
    }


def submit_exam_session(
    session_id: str,
    answers: dict[str, object],
    *,
    language: Language = "en",
) -> dict[str, object]:
    now_mono = time.monotonic()
    with _SESSIONS_LOCK:
        session = _SESSIONS.get(session_id)
        if session is None:
            raise ExamNotFoundError("Exam session not found.")
        if now_mono - session.created_at > SESSION_TTL_SECONDS:
            _SESSIONS.pop(session_id, None)
            raise ExamSessionExpiredError("Exam session TTL has expired.")

    with session.lock:
        # Check TTL again inside lock
        now_inside = time.monotonic()
        if now_inside - session.created_at > SESSION_TTL_SECONDS:
            with _SESSIONS_LOCK:
                _SESSIONS.pop(session_id, None)
            raise ExamSessionExpiredError("Exam session TTL has expired.")

        # Idempotent return when already definitively graded
        if session.submitted_report is not None and not session.submitted_report.get("provisional"):
            return {**session.submitted_report, "already_submitted": True}

        is_resume = session.frozen_answers is not None

        # First submission: enforce exam time limit and freeze answers atomically
        if session.frozen_answers is None:
            if (
                session.expires_at is not None
                and now_inside > session.expires_at + AUTO_SUBMIT_GRACE_SECONDS
            ):
                raise ExamTimeExpiredError(
                    "Exam time limit exceeded; late submissions are rejected."
                )
            raw_elapsed = max(0, round(now_inside - session.created_at))
            session.frozen_elapsed_seconds = (
                min(session.duration_seconds, raw_elapsed)
                if session.duration_seconds is not None
                else raw_elapsed
            )
            session.frozen_timed_out = bool(
                session.expires_at is not None and now_inside > session.expires_at
            )
            session.frozen_answers = dict(answers)

        frozen = session.frozen_answers
        assert frozen is not None

        grading_start = time.monotonic()
        for q in session.questions:
            prev = session.item_results.get(q.id)
            if prev is not None and prev["status"] != "evaluation_error":
                continue

            raw_ans = frozen.get(q.id)
            if raw_ans is None or (isinstance(raw_ans, str) and not raw_ans.strip()):
                status = "unanswered"
                earned = 0.0
            elif time.monotonic() - grading_start > MAX_GRADING_BUDGET_SECONDS:
                status = "evaluation_error"
                earned = 0.0
            else:
                try:
                    res = run_isolated(
                        _grade_single_item,
                        (q.id, raw_ans, language),
                        timeout=PER_QUESTION_TIMEOUT_SECONDS,
                    )
                    status = str(res["verdict"])
                    earned = q.points if status == "correct" else 0.0
                except (ExpressionError, ValueError, TypeError):
                    status = "incorrect"
                    earned = 0.0
                except (CalculationTimeout, WorkerResourceError, WorkerFailure):
                    status = "evaluation_error"
                    earned = 0.0

            session.item_results[q.id] = {
                "id": q.id,
                "discipline": q.discipline,
                "skill": q.skill,
                "statement": q.statement,
                "submitted": raw_ans if raw_ans not in (None, "") else None,
                "status": status,
                "points_earned": earned,
                "points_possible": q.points,
                "expected_answer": q.expected_answer,
                "solution": q.solution,
                "correction_method": q.correction_method,
            }

        total_possible = sum(q.points for q in session.questions)
        earned_points = 0.0
        counts = {
            "correct": 0,
            "incorrect": 0,
            "unanswered": 0,
            "inconclusive": 0,
            "evaluation_error": 0,
        }
        by_discipline: dict[str, dict[str, object]] = {}
        by_skill: dict[str, dict[str, object]] = {}
        items_report: list[dict[str, object]] = []

        for q in session.questions:
            item = session.item_results[q.id]
            st = str(item["status"])
            counts[st] = counts.get(st, 0) + 1
            earned_points += float(item["points_earned"])  # type: ignore[arg-type]

            d_stat = by_discipline.setdefault(q.discipline, {"correct": 0, "total": 0})
            d_stat["total"] = int(d_stat["total"]) + 1
            if st == "correct":
                d_stat["correct"] = int(d_stat["correct"]) + 1

            s_stat = by_skill.setdefault(
                q.skill, {"discipline": q.discipline, "correct": 0, "total": 0}
            )
            s_stat["total"] = int(s_stat["total"]) + 1
            if st == "correct":
                s_stat["correct"] = int(s_stat["correct"]) + 1

            items_report.append(item)

        score_on_20 = (
            round((earned_points / total_possible) * 20.0, 2) if total_possible > 0 else 0.0
        )
        provisional = counts["inconclusive"] > 0 or counts["evaluation_error"] > 0

        weak_skills: list[str] = []
        insufficient_sample_skills: list[str] = []
        for skill, st_map in by_skill.items():
            tot = int(st_map["total"])
            cor = int(st_map["correct"])
            if tot < 2:
                insufficient_sample_skills.append(skill)
            elif cor / tot < 0.7:
                weak_skills.append(skill)

        report: dict[str, object] = {
            "session_id": session.session_id,
            "already_submitted": is_resume and not provisional,
            "provisional": provisional,
            "timed_out": session.frozen_timed_out,
            "elapsed_seconds": session.frozen_elapsed_seconds,
            "score_on_20": score_on_20,
            "earned_points": round(earned_points, 2),
            "total_points": round(total_possible, 2),
            "counts": counts,
            "by_discipline": by_discipline,
            "by_skill": by_skill,
            "weak_skills": weak_skills,
            "insufficient_sample_skills": insufficient_sample_skills,
            "items": items_report,
        }
        session.submitted_report = report
        return report
