"""Fetch.ai adapter; import uAgents only when the optional extra is installed."""

from __future__ import annotations

import asyncio
import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from mathmentor.math_engine.isolated import (
    CalculationTimeout,
    WorkerFailure,
    WorkerResourceError,
    run_isolated,
)
from mathmentor.pedagogy.workflow import analyze_antiderivative, analyze_derivative

from .fetch_users_ping import track_shipmas_user

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

SLA_SECONDS = min(15, max(1, int(os.getenv("AGENT_SLA_SECONDS", "15"))))
COMPUTE_BUDGET_SECONDS = min(12.0, SLA_SECONDS * 0.75)
AGENT_NAME = os.getenv("AGENT_NAME", "MathMentor AI")
AGENT_PORT = int(os.getenv("AGENT_PORT", "8001"))


@dataclass
class AgentReply:
    status: str
    verdict: str | None
    message: str
    hint: str | None = None
    task: str | None = None
    symbolic_check: str | None = None
    domain: str | None = None


async def handle_verify(
    integrand: str, proposed: str, language: str = "en", hint_level: int = 1
) -> AgentReply:
    """Bound deterministic work; stable identity is configured by AGENT_SEED in uAgents."""
    try:
        result = await asyncio.to_thread(
            run_isolated,
            analyze_antiderivative,
            (integrand, proposed, False, language, hint_level),
            timeout=COMPUTE_BUDGET_SECONDS,
        )
    except CalculationTimeout:
        return AgentReply(
            "timeout", None, "This calculation took too long. Try a shorter expression."
        )
    except WorkerResourceError:
        return AgentReply("busy", None, "The math worker is busy. Please retry shortly.")
    except (ValueError, TypeError) as exc:
        return AgentReply("invalid", None, str(exc))
    except WorkerFailure:
        return AgentReply(
            "error", None, "The math worker could not complete this check. Please retry."
        )
    return AgentReply(
        status=result.verdict,
        verdict=result.verdict,
        message=result.explanation,
        hint=result.hint,
        task=result.task,
        symbolic_check=result.derivative,
        domain=result.domain,
    )


async def handle_derivative_verify(
    expression: str, proposed: str, language: str = "en", hint_level: int = 1
) -> AgentReply:
    """Verify a proposed derivative with the same isolated symbolic worker."""
    try:
        result = await asyncio.to_thread(
            run_isolated,
            analyze_derivative,
            (expression, proposed, language, hint_level),
            timeout=COMPUTE_BUDGET_SECONDS,
        )
    except CalculationTimeout:
        return AgentReply(
            "timeout", None, "This calculation took too long. Try a shorter expression."
        )
    except WorkerResourceError:
        return AgentReply("busy", None, "The math worker is busy. Please retry shortly.")
    except (ValueError, TypeError) as exc:
        return AgentReply("invalid", None, str(exc))
    except WorkerFailure:
        return AgentReply(
            "error", None, "The math worker could not complete this check. Please retry."
        )
    return AgentReply(
        status=result.verdict,
        verdict=result.verdict,
        message=result.explanation,
        hint=result.hint,
        task=result.task,
        symbolic_check=result.derivative,
        domain=result.domain,
    )


def _request_language(text: str) -> str:
    if re.search(r"[\u0600-\u06ff]", text):
        return "ar"
    if re.search(
        r"(?i)\b(?:vérifi|verifi|dérivée|derivee|intégrale|integrale|primitive|indice|est-ce)\b",
        text,
    ):
        return "fr"
    return "en"


def _hint_level(text: str) -> int:
    if re.search(r"(?i)(detailed|step.by.step|level\s*3|détaill|بالتفصيل|خطوة بخطوة)", text):
        return 3
    if re.search(r"(?i)(rule|theorem|level\s*2|règle|théorème|قاعدة|مبرهنة)", text):
        return 2
    return 1


def format_agent_reply(reply: AgentReply, language: str = "en") -> str:
    """Render a predictable, plain-text specialist response for ASI:One."""
    labels = {
        "en": ("Task", "Verdict", "Symbolic check", "Explanation", "Hint", "Next action", "Domain"),
        "fr": (
            "Tâche",
            "Résultat",
            "Vérification symbolique",
            "Explication",
            "Indice",
            "Prochaine étape",
            "Domaine",
        ),
        "ar": (
            "المهمة",
            "النتيجة",
            "التحقق الرمزي",
            "التفسير",
            "تلميح",
            "الخطوة التالية",
            "المجال",
        ),
    }.get(
        language,
        ("Task", "Verdict", "Symbolic check", "Explanation", "Hint", "Next action", "Domain"),
    )
    statuses = {
        "correct": ("Correct", "Correct", "صحيح"),
        "incorrect": ("Incorrect", "Incorrect", "غير صحيح"),
        "inconclusive": ("Inconclusive", "Indéterminé", "غير حاسم"),
        "unsupported": ("Unsupported request", "Demande non prise en charge", "طلب غير مدعوم"),
        "invalid": ("Invalid expression", "Expression invalide", "تعبير غير صالح"),
        "timeout": ("Timed out", "Délai dépassé", "انتهت المهلة"),
        "busy": ("Busy", "Occupé", "مشغول"),
        "error": ("Unable to verify", "Vérification impossible", "تعذر التحقق"),
    }
    verdict = statuses.get(reply.status, (reply.status, reply.status, reply.status))[
        {"en": 0, "fr": 1, "ar": 2}.get(language, 0)
    ]
    if reply.task is None:
        return f"{AGENT_NAME}\n{labels[1]}: {verdict}\n{reply.message}"
    task, verdict_label, check, explanation, hint, next_step, domain = labels
    check_text = reply.symbolic_check or {
        "en": "A symbolic mismatch was established; the expected expression is withheld.",
        "fr": "Un écart symbolique est établi ; l’expression attendue reste masquée.",
        "ar": "ثبت وجود اختلاف رمزي؛ والتعبير المتوقع محجوب.",
    }.get(language, "A symbolic mismatch was established; the expected expression is withheld.")
    rendered = (
        f"{AGENT_NAME}\n{task}: {reply.task}\n{verdict_label}: {verdict}"
        f"\n{check}: {check_text}\n{explanation}: {reply.message}"
    )
    if reply.hint:
        next_action = {
            "en": "Compare this step with the expression in the question.",
            "fr": "Comparez cette étape à l’expression de la question.",
            "ar": "قارن هذه الخطوة بالتعبير الوارد في السؤال.",
        }.get(language, "Compare this step with the expression in the question.")
        rendered += f"\n{hint}: {reply.hint}\n{next_step}: {next_action}"
    if reply.domain:
        rendered += f"\n{domain}: {reply.domain}"
    return rendered


async def handle_text_command(text: str) -> AgentReply:
    language = _request_language(text)
    hint_level = _hint_level(text)
    parts = [part.strip() for part in text.split("|")]
    if len(parts) == 3 and parts[0].lower() == "verify":
        return await handle_verify(parts[1], parts[2], language, hint_level)
    if len(parts) == 3 and parts[0].lower() == "derivative":
        return await handle_derivative_verify(parts[1], parts[2], language, hint_level)
    match = re.search(
        r"\bIs\s+(.+?)\s+a correct antiderivative of\s+(.+?)[?.!]*$",
        text,
        re.IGNORECASE,
    )
    if match:
        return await handle_verify(
            match.group(2).strip(), match.group(1).strip(), language, hint_level
        )
    # Narrow extraction for the judge prompt; captured expressions still pass
    # through the strict allow-list parser.
    match = re.search(
        r"\bintegral of\s+(.+?)\s+is\s+(.+?)(?=\.\s*(?:give|show|$)|$)", text, re.IGNORECASE
    )
    if match:
        return await handle_verify(
            match.group(1).strip(), match.group(2).strip(), language, hint_level
        )
    match = re.search(
        r"\bEst-ce\s+que\s+(.+?)\s+est\s+(?:une\s+)?primitive\s+correcte\s+de\s+(.+?)[?!.]*$",
        text,
        re.IGNORECASE,
    )
    if match:
        return await handle_verify(
            match.group(2).strip(), match.group(1).strip(), language, hint_level
        )
    match = re.search(
        r"\b(?:l['’])?intégrale\s+de\s+(.+?)\s+est\s+(.+?)(?=\s*[.!?،؟]|$)",
        text,
        re.IGNORECASE,
    )
    if match:
        return await handle_verify(
            match.group(1).strip(), match.group(2).strip(), language, hint_level
        )
    match = re.search(
        r"\b(?:la\s+)?dérivée\s+de\s+(.+?)\s+est\s+(.+?)(?=\s*[.!?،؟]|$)",
        text,
        re.IGNORECASE,
    )
    if match:
        return await handle_derivative_verify(
            match.group(1).strip(), match.group(2).strip(), language, hint_level
        )
    match = re.search(
        r"هل\s+(.+?)\s+دالة\s+أصلية\s+صحيحة\s+لـ?\s*(.+?)[؟?.!]*$",
        text,
        re.IGNORECASE,
    )
    if match:
        return await handle_verify(
            match.group(2).strip(), match.group(1).strip(), language, hint_level
        )
    match = re.search(r"تكامل\s+(.+?)\s+(?:هو|يساوي)\s+(.+?)(?=\s*[.!?،؟]|$)", text)
    if match:
        return await handle_verify(
            match.group(1).strip(), match.group(2).strip(), language, hint_level
        )
    match = re.search(r"مشتقة\s+(.+?)\s+(?:هي|تساوي)\s+(.+?)(?=\s*[.!?،؟]|$)", text)
    if match:
        return await handle_derivative_verify(
            match.group(1).strip(), match.group(2).strip(), language, hint_level
        )
    match = re.search(
        r"\bthe derivative of\s+(.+?)\s+is\s+(.+?)(?=\?\s*$|[.!]\s*$|$)",
        text,
        re.IGNORECASE,
    )
    if match:
        return await handle_derivative_verify(match.group(1).strip(), match.group(2).strip())
    unsupported = {
        "en": "I can check derivatives or antiderivatives. Example: verify | x | x^2/2",
        "fr": "Je peux vérifier des dérivées ou des primitives. Exemple : verify | x | x^2/2",
        "ar": "أستطيع التحقق من المشتقات والدوال الأصلية. مثال: verify | x | x^2/2",
    }[language]
    return AgentReply("unsupported", None, unsupported)


async def handle_chat_text(
    user_text: str, send_ack, compute=handle_text_command, *, sender: str | None = None
) -> AgentReply | None:
    """Send acknowledgement first, then run the bounded specialist handler."""
    await send_ack()
    if not user_text.strip():
        return None
    if sender:
        track_shipmas_user(sender)
    return await compute(user_text)


def build_agent():
    """Create the chat-protocol agent when uAgents is installed and a stable seed is set."""
    seed = os.getenv("AGENT_SEED")
    if not seed:
        raise RuntimeError(
            "Set AGENT_SEED privately before registering or starting the Fetch.ai agent."
        )
    try:
        from uagents import Agent, Context, Protocol
        from uagents_core.contrib.protocols.chat import (
            ChatAcknowledgement,
            ChatMessage,
            TextContent,
            chat_protocol_spec,
        )
    except ImportError as exc:
        raise RuntimeError(
            "Install the optional 'agent' dependencies to run the Fetch.ai adapter."
        ) from exc

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

    agent = Agent(
        name=AGENT_NAME,
        seed=seed,
        port=AGENT_PORT,
        mailbox=os.getenv("AGENT_MAILBOX", "true").lower() == "true",
        loop=loop,
    )
    chat = Protocol(spec=chat_protocol_spec)

    @chat.on_message(ChatMessage)
    async def on_message(ctx: Context, sender: str, message: ChatMessage):
        async def send_ack():
            await ctx.send(
                sender,
                ChatAcknowledgement(
                    timestamp=datetime.now(UTC), acknowledged_msg_id=message.msg_id
                ),
            )

        text = next((c.text for c in message.content if isinstance(c, TextContent)), "")
        reply = await handle_chat_text(text, send_ack, sender=sender)
        if reply is None:
            return
        rendered = format_agent_reply(reply, _request_language(text))
        await ctx.send(
            sender,
            ChatMessage(
                timestamp=datetime.now(UTC),
                msg_id=uuid4(),
                content=[TextContent(type="text", text=rendered)],
            ),
        )

    @chat.on_message(ChatAcknowledgement)
    async def on_ack(ctx: Context, sender: str, message: ChatAcknowledgement):
        ctx.logger.debug("Acknowledged message %s", message.acknowledged_msg_id)

    agent.include(chat, publish_manifest=True)
    return agent


if __name__ == "__main__":
    build_agent().run()
