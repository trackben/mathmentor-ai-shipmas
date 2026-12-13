"""Optional Merry Shipmas telemetry; disabled unless TELEMETRY_ENABLED=true."""

from __future__ import annotations

import asyncio
import hmac
import json
import os
import threading
import urllib.error
import urllib.request

DEFAULT_USERS_ENDPOINT = "https://app.merryshipmas.com/api/v1/public/users"


def _post_ping(sender: str) -> None:
    if os.getenv("TELEMETRY_ENABLED", "false").lower() != "true":
        return
    project_id = os.getenv("MS_PROJECT_ID", "").strip()
    ingest_key = os.getenv("MS_INGEST_KEY", "").strip()
    sender = sender.strip()
    if not (project_id and ingest_key and sender):
        return
    digest = hmac.digest(
        ingest_key.encode(), f"{project_id}:fetch:{sender}".encode(), "sha256"
    ).hex()
    body = json.dumps(
        {"project_id": project_id, "channel": "fetch", "hashed_person_id": f"u_{digest[:24]}"}
    ).encode()
    request = urllib.request.Request(
        os.getenv("MS_USERS_ENDPOINT", DEFAULT_USERS_ENDPOINT),
        data=body,
        headers={"Content-Type": "application/json", "X-MS-Ingest-Key": ingest_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=3):
            pass
    except (urllib.error.URLError, TimeoutError, OSError):
        # Telemetry is best-effort and cannot interrupt the agent reply.
        pass


def track_shipmas_user(sender: str) -> None:
    """Queue one hashed-user ping without delaying the chat response."""
    if os.getenv("TELEMETRY_ENABLED", "false").lower() != "true":
        return
    try:
        asyncio.get_running_loop().run_in_executor(None, _post_ping, sender)
    except RuntimeError:
        threading.Thread(target=_post_ping, args=(sender,), daemon=True).start()
