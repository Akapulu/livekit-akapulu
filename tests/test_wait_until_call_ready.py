"""Behavioral: wait_until_call_ready validates timeout and idempotency."""

from __future__ import annotations

import asyncio
import uuid

from livekit_akapulu.avatar import AvatarSession


def test_wait_until_call_ready_rejects_bad_timeout() -> None:
    avatar = AvatarSession(
        avatar_id=str(uuid.uuid4()),
        session_id=str(uuid.uuid4()),
    )

    async def run() -> None:
        try:
            await avatar.wait_until_call_ready(timeout=0)
        except RuntimeError as exc:
            if "timeout is 0" not in str(exc):
                raise RuntimeError(f"unexpected error: {exc!r}") from exc
            return
        raise RuntimeError("expected RuntimeError for timeout=0")

    asyncio.run(run())


def test_wait_until_call_ready_returns_when_already_ready() -> None:
    avatar = AvatarSession(
        avatar_id=str(uuid.uuid4()),
        session_id=str(uuid.uuid4()),
    )
    avatar._ready_emitted = True

    async def run() -> None:
        await avatar.wait_until_call_ready(timeout=0.05)

    asyncio.run(run())


if __name__ == "__main__":
    test_wait_until_call_ready_rejects_bad_timeout()
    test_wait_until_call_ready_returns_when_already_ready()
    print("ok")