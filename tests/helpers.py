"""Small helpers shared by the test modules (importable without side effects)."""
import asyncio
import base64
import json

import itsdangerous

OWNER = "owner@example.com"
TEST_API_KEY = "test-anthropic-key"


def run(coro):
    """Run a coroutine to completion (the suite has no async test plugin)."""
    return asyncio.run(coro)


def make_session_cookie(email: str) -> str:
    """A validly signed session cookie, as the app itself would issue."""
    from backend.config import settings

    signer = itsdangerous.TimestampSigner(settings.SECRET_KEY)
    payload = base64.b64encode(json.dumps({"email": email}).encode("utf-8"))
    return signer.sign(payload).decode("utf-8")


def stub_ai_complete(monkeypatch, reply="", *, error=None):
    """Stub backend.services.ai.complete and return the recorded call list."""
    from backend.services import ai

    calls = []

    async def _fake_complete(_db, system, prompt, max_tokens=1500):
        calls.append({"system": system, "prompt": prompt, "max_tokens": max_tokens})
        if error is not None:
            raise error
        if callable(reply):
            return reply(system, prompt, max_tokens)
        return reply

    monkeypatch.setattr(ai, "complete", _fake_complete)
    return calls
