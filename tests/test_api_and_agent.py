import asyncio
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
from mathmentor.agent_adapter import agent, fetch_users_ping
from mathmentor.api import main
from mathmentor.math_engine import isolated
from mathmentor.math_engine.isolated import CalculationTimeout, WorkerFailure, run_isolated


def test_api_vertical_slice_and_health():
    async def run():
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            health = await client.get("/api/health")
            assert health.json()["llm_required"] is False
            response = await client.post(
                "/api/calculus/verify-antiderivative",
                json={
                    "integrand": "x*exp(x^2)",
                    "proposed": "exp(x^2)",
                    "reveal_answer": False,
                },
            )
        return health, response

    health, response = asyncio.run(run())
    assert health.status_code == 200
    assert response.status_code == 200
    assert response.json()["verdict"] == "incorrect"
    assert response.json()["expected"] is None


def test_api_rejects_invalid_expression():
    async def run():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=main.app), base_url="http://test"
        ) as client:
            response = await client.post(
                "/api/calculus/derivative", json={"expression": "open('x')"}
            )
        return response

    response = asyncio.run(run())
    assert response.status_code == 422


def test_matrix_and_fourier_request_bounds():
    import pytest
    from pydantic import ValidationError

    for value in ([[1] * 9], [[1e13]]):
        with pytest.raises(ValidationError):
            main.MatrixAnswerRequest(rows=[[1]], proposed=value, operation="transpose")
        with pytest.raises(ValidationError):
            main.MatrixRequest(rows=[[1]], other=value, operation="add")
    with pytest.raises(ValidationError):
        main.FourierVerifyRequest(expression="x", a0="0", an=["x" * 241], bn=["0"])
    with pytest.raises(ValidationError):
        main.FourierVerifyRequest(expression="x", a0="0", an=["0", "0"], bn=["0"])


def test_api_guard_rejects_oversized_body_and_busy_requests():
    async def run():
        entered = asyncio.Event()
        release = asyncio.Event()

        async def downstream(scope, receive, send):
            entered.set()
            await release.wait()
            await main.JSONResponse({"ok": True})(scope, receive, send)

        guard = main.ApiGuard(downstream)
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=guard), base_url="http://test"
        ) as client:
            oversized = await client.post("/api/test", content=b"x" * 65537)
            first = asyncio.create_task(client.post("/api/test", content=b"{}"))
            await entered.wait()
            busy = await client.post("/api/test", content=b"{}")
            release.set()
            completed = await first
        assert oversized.status_code == 413
        assert busy.status_code == 503
        assert completed.status_code == 200

    asyncio.run(run())


def test_api_exposes_bounded_analysis_ode_and_reproducible_exercises():
    async def run():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=main.app), base_url="http://test"
        ) as client:
            derivative = await client.post(
                "/api/calculus/derivative",
                json={"expression": "sin(x^2)", "proposed": "2*x*cos(x^2)", "language": "fr"},
            )
            incorrect_derivative = await client.post(
                "/api/calculus/derivative",
                json={"expression": "sin(x^2)", "proposed": "cos(x^2)"},
            )
            limit = await client.post(
                "/api/calculus/limit", json={"expression": "x/x", "point": "0"}
            )
            ode = await client.post(
                "/api/ode/verify-first-order",
                json={
                    "rhs": "x",
                    "proposed": "x^2/2",
                    "initial_conditions": [{"point": "0", "value": "0"}],
                },
            )
            exercises = await client.post("/api/exercises/generate", json={"seed": 9, "count": 60})
            exercise_id = exercises.json()["exercises"][0]["id"]
            exercise_hidden = await client.get(f"/api/exercises/{exercise_id}")
            exercise_revealed = await client.get(
                f"/api/exercises/{exercise_id}?reveal_solution=true"
            )
        return (
            derivative,
            incorrect_derivative,
            limit,
            ode,
            exercises,
            exercise_hidden,
            exercise_revealed,
        )

    derivative, incorrect_derivative, limit, ode, exercises, hidden, revealed = asyncio.run(run())
    assert derivative.status_code == 200 and derivative.json()["verdict"] == "correct"
    assert incorrect_derivative.status_code == 200
    assert incorrect_derivative.json()["derivative"] is None
    assert incorrect_derivative.json()["difference"] is None
    assert limit.status_code == 200 and limit.json()["domain"].find("x != 0") >= 0
    assert ode.status_code == 200 and ode.json()["verified"] is True
    assert exercises.status_code == 200 and exercises.json()["count"] == 60
    assert all("expected_answer" not in item for item in exercises.json()["exercises"])
    assert len({item["expression"] for item in exercises.json()["exercises"]}) == 60
    assert "expected_answer" not in hidden.json()
    assert "expected_answer" in revealed.json()


def test_api_computation_timeout_fallback(monkeypatch):
    def timeout(_call, _args, timeout):
        raise CalculationTimeout(f"timed out after {timeout}")

    monkeypatch.setattr(main, "run_isolated", timeout)
    monkeypatch.setattr(main, "TIMEOUT", 0.01)

    async def run():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=main.app), base_url="http://test"
        ) as client:
            response = await client.post("/api/calculus/derivative", json={"expression": "x"})
        return response

    response = asyncio.run(run())
    assert response.status_code == 408
    assert "timed out" in response.json()["detail"]


def test_agent_sends_chat_acknowledgement_before_computation():
    sequence = []

    async def ack():
        sequence.append("ack")

    async def compute(text):
        sequence.append("compute")
        return agent.AgentReply("correct", "correct", "verified")

    asyncio.run(agent.handle_chat_text("verify | x | x^2/2", ack, compute))
    assert sequence == ["ack", "compute"]


def test_agent_skips_telemetry_for_empty_chat_control(monkeypatch):
    sequence = []

    async def ack():
        sequence.append("ack")

    async def compute(_text):
        sequence.append("compute")

    monkeypatch.setattr(agent, "track_shipmas_user", lambda _sender: sequence.append("ping"))
    reply = asyncio.run(agent.handle_chat_text("  ", ack, compute, sender="test-sender"))
    assert reply is None
    assert sequence == ["ack"]


def test_agent_acknowledges_before_telemetry_and_calculation(monkeypatch):
    sequence = []

    async def ack():
        sequence.append("ack")

    async def compute(_text):
        sequence.append("compute")
        return agent.AgentReply("correct", "correct", "verified")

    monkeypatch.setattr(agent, "track_shipmas_user", lambda _sender: sequence.append("ping"))
    asyncio.run(agent.handle_chat_text("verify | x | x^2/2", ack, compute, sender="test-sender"))
    assert sequence == ["ack", "ping", "compute"]


def test_uagents_chat_protocol_agent_constructs_offline(monkeypatch):
    monkeypatch.setenv("AGENT_SEED", "local-only-smoke-seed-not-for-registration")
    monkeypatch.setenv("AGENT_MAILBOX", "false")
    instance = agent.build_agent()
    second = agent.build_agent()
    try:
        assert instance.address.startswith("agent1")
        assert instance.address == second.address
        assert len(instance.protocols) == 1
    finally:
        for loop in (instance._loop, second._loop):
            for task in asyncio.all_tasks(loop):
                task.cancel()
            loop.run_until_complete(asyncio.sleep(0))
        instance._loop.close()
        second._loop.close()
        asyncio.set_event_loop(None)


def test_agent_parses_judge_prompt_and_uses_real_symbolic_tool():
    prompt = "Verify my answer: the integral of x*exp(x^2) is exp(x^2). Give me a hint without revealing the answer."
    reply = asyncio.run(agent.handle_text_command(prompt))
    assert reply.verdict == "incorrect"
    assert "2*x*exp(x**2)" in reply.message
    assert reply.hint and "chain rule" in reply.hint


def test_agent_changed_input_uses_symbolic_verifier():
    prompt = "Verify my answer: the integral of 2*x*exp(x^2) is exp(x^2)."
    reply = asyncio.run(agent.handle_text_command(prompt))
    assert reply.verdict == "correct"


def test_agent_verifies_corrected_followup_answer():
    reply = asyncio.run(agent.handle_text_command("verify | x*exp(x^2) | 1/2*exp(x^2)"))
    assert reply.status == "correct"
    assert reply.verdict == "correct"


def test_agent_verifies_requested_natural_language_variants():
    incorrect = asyncio.run(
        agent.handle_text_command(
            "Verify my answer: the integral of x*exp(x^2) is exp(x^2). "
            "Give me a hint without revealing the answer."
        )
    )
    correct = asyncio.run(
        agent.handle_text_command("Is exp(x^2)/2 a correct antiderivative of x*exp(x^2)?")
    )
    derivative = asyncio.run(
        agent.handle_text_command("Verify whether the derivative of sin(x^2) is 2*x*cos(x^2).")
    )
    assert incorrect.status == "incorrect"
    assert incorrect.hint and "chain rule" in incorrect.hint
    assert "1/2*exp" not in incorrect.message
    assert correct.status == "correct"
    assert derivative.status == "correct"
    assert "2*x*cos(x**2)" in derivative.message


def test_agent_rejects_unsafe_derivative_expression():
    reply = asyncio.run(
        agent.handle_text_command(
            "Verify whether the derivative of __import__('os').system('whoami') is 0."
        )
    )
    assert reply.status == "invalid"
    assert reply.verdict is None


def test_agent_parses_and_localizes_french_calculus_request():
    reply = asyncio.run(
        agent.handle_text_command(
            "Vérifie ma réponse : l’intégrale de x*exp(x^2) est exp(x^2). "
            "Donne-moi un indice sans révéler la réponse."
        )
    )
    rendered = agent.format_agent_reply(reply, "fr")
    assert reply.status == "incorrect"
    assert reply.hint and "chaîne" in reply.hint
    assert "Vérification symbolique" in rendered
    assert "Domaine" in rendered


def test_agent_parses_and_localizes_arabic_calculus_request():
    reply = asyncio.run(
        agent.handle_text_command(
            "تحقق من إجابتي: تكامل x*exp(x^2) هو exp(x^2). أعطني تلميحًا دون كشف الإجابة."
        )
    )
    rendered = agent.format_agent_reply(reply, "ar")
    assert reply.status == "incorrect"
    assert reply.hint and "قاعدة السلسلة" in reply.hint
    assert "التحقق الرمزي" in rendered
    assert "المجال" in rendered


def test_agent_parses_french_and_arabic_derivative_prompts():
    french = asyncio.run(agent.handle_text_command("La dérivée de sin(x^2) est 2*x*cos(x^2)."))
    arabic = asyncio.run(agent.handle_text_command("مشتقة sin(x^2) هي 2*x*cos(x^2)."))
    assert french.status == "correct"
    assert arabic.status == "correct"
    assert french.task == arabic.task == "derivative_verification"


def test_incorrect_derivative_agent_response_withholds_expected_expression():
    reply = asyncio.run(agent.handle_text_command("the derivative of sin(x^2) is cos(x^2)"))
    rendered = agent.format_agent_reply(reply, "en")
    assert reply.verdict == "incorrect"
    assert reply.symbolic_check is None
    assert "2*x*cos" not in rendered
    assert "expected expression is withheld" in rendered


def test_agent_returns_structured_unsupported_task():
    reply = asyncio.run(agent.handle_text_command("Tell me a joke"))
    assert reply.status == "unsupported"
    assert reply.verdict is None


def test_agent_timeout_returns_clean_fallback(monkeypatch):
    def timeout(*_args, **_kwargs):
        raise CalculationTimeout("test deadline")

    monkeypatch.setattr(agent, "run_isolated", timeout)
    reply = asyncio.run(agent.handle_verify("x", "x^2"))
    assert reply.status == "timeout"
    assert "too long" in reply.message


def test_agent_worker_error_returns_safe_structured_fallback(monkeypatch):
    def fail(*_args, **_kwargs):
        raise WorkerFailure("internal worker detail")

    monkeypatch.setattr(agent, "run_isolated", fail)
    reply = asyncio.run(agent.handle_verify("x", "x^2"))
    assert reply.status == "error"
    assert "internal worker detail" not in reply.message


def spin_forever():
    while True:
        pass


def allocate_over_limit():
    data = bytearray(700 * 1024 * 1024)
    for offset in range(0, len(data), 4096):
        data[offset] = 1
    return len(data)


def sleep_for_worker_slot():
    time.sleep(0.8)
    return "finished"


def worker_ready():
    return "ready"


def test_isolated_worker_is_terminated_at_wall_deadline():
    import time

    started = time.monotonic()
    with pytest.raises(CalculationTimeout):
        run_isolated(spin_forever, timeout=0.2)
    assert time.monotonic() - started < 3


def test_isolated_worker_recovers_after_timeout():
    with pytest.raises(CalculationTimeout):
        run_isolated(spin_forever, timeout=0.2)
    assert run_isolated(worker_ready, timeout=8) == "ready"


def test_simultaneous_worker_request_returns_bounded_busy_response():
    started = threading.Event()

    def first_request():
        started.set()
        return run_isolated(sleep_for_worker_slot, timeout=8)

    with ThreadPoolExecutor(max_workers=1) as executor:
        first = executor.submit(first_request)
        assert started.wait(timeout=1)
        deadline = time.monotonic() + 1
        while isolated._WORKER_SLOTS.acquire(blocking=False):
            isolated._WORKER_SLOTS.release()
            if time.monotonic() >= deadline:
                pytest.fail("First request did not occupy the bounded worker slot.")
            time.sleep(0.005)
        with pytest.raises(isolated.WorkerCapacityError):
            run_isolated(worker_ready, timeout=0.1)
        assert first.result(timeout=10) == "finished"


def test_isolated_worker_memory_cap_prevents_large_allocation():
    with pytest.raises(WorkerFailure):
        run_isolated(allocate_over_limit, timeout=4, memory_mb=512)


def test_isolated_worker_capacity_returns_bounded_busy_fallback(monkeypatch):
    monkeypatch.setattr(isolated, "_WORKER_SLOTS", isolated.threading.BoundedSemaphore(0))
    with pytest.raises(isolated.WorkerCapacityError):
        run_isolated(lambda: None, timeout=0.1)


def test_agent_worker_capacity_returns_structured_busy_fallback(monkeypatch):
    def busy(*_args, **_kwargs):
        raise isolated.WorkerCapacityError("internal capacity detail")

    monkeypatch.setattr(agent, "run_isolated", busy)
    reply = asyncio.run(agent.handle_verify("x", "x^2"))
    assert reply.status == "busy"
    assert "internal capacity detail" not in reply.message


def test_telemetry_disabled_by_default(monkeypatch):
    monkeypatch.delenv("TELEMETRY_ENABLED", raising=False)
    monkeypatch.setenv("MS_PROJECT_ID", "test-project")
    monkeypatch.setenv("MS_INGEST_KEY", "test-secret")
    monkeypatch.setattr(
        fetch_users_ping, "_post_ping", lambda _: pytest.fail("must remain disabled")
    )
    fetch_users_ping.track_shipmas_user("agent1qtest")


def test_telemetry_posts_only_hmac_identity(monkeypatch):
    monkeypatch.setenv("TELEMETRY_ENABLED", "true")
    monkeypatch.setenv("MS_PROJECT_ID", "demo-project")
    monkeypatch.setenv("MS_INGEST_KEY", "local-test-ingest-key")
    captured = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    def fake_urlopen(request, timeout):
        captured["body"] = json.loads(request.data)
        captured["headers"] = request.headers
        captured["timeout"] = timeout
        return Response()

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    sender = "agent1q-private-sender"
    fetch_users_ping._post_ping(sender)
    assert sender not in json.dumps(captured["body"])
    assert set(captured["body"]) == {"project_id", "channel", "hashed_person_id"}
    assert captured["body"]["project_id"] == "demo-project"
    assert captured["body"]["channel"] == "fetch"
    assert captured["body"]["hashed_person_id"].startswith("u_")
    assert len(captured["body"]["hashed_person_id"]) == 26
    assert captured["timeout"] == 3


def test_telemetry_dispatch_is_non_blocking_without_event_loop(monkeypatch):
    import threading
    import time

    monkeypatch.setenv("TELEMETRY_ENABLED", "true")
    monkeypatch.setenv("MS_PROJECT_ID", "demo-project")
    monkeypatch.setenv("MS_INGEST_KEY", "local-test-ingest-key")
    completed = threading.Event()

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

    def slow_urlopen(_request, timeout):
        time.sleep(0.3)
        completed.set()
        return Response()

    monkeypatch.setattr("urllib.request.urlopen", slow_urlopen)
    started = time.monotonic()
    fetch_users_ping.track_shipmas_user("agent1q-private-sender")
    assert time.monotonic() - started < 0.15
    assert completed.wait(1)
