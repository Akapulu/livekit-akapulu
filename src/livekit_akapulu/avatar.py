"""Send assistant audio to the Akapulu avatar worker over LiveKit DataStream.

``AvatarSession.start`` mints an Avatar participant JWT (publish_on_behalf of
the voice agent), POSTs ``/api/live-sessions/`` with ``transport=livekit``,
and replaces the agent audio tail with ``DataStreamAudioOutput`` (byte stream
topic ``lk.audio_stream`` plus playback RPCs).

Pass ``session_id`` from ``create_akapulu_livekit_call`` (or a prior live-sessions
POST) to skip mint + POST. Await ``wait_until_call_ready`` before greeting.

``AKAPULU_API_KEY`` and ``AKAPULU_AVATAR_ID`` come from the environment
(``AKAPULU_API_KEY`` only when this session must POST). The API origin is the
Akapulu Labs production API.
"""

from __future__ import annotations

import asyncio
import logging
import os
import uuid

import aiohttp
from livekit import rtc
from livekit.agents import (
    NOT_GIVEN,
    AgentSession,
    NotGivenOr,
    get_job_context,
    utils,
)
from livekit.agents.utils import is_given
from livekit.agents.voice.avatar import (
    AvatarSession as BaseAvatarSession,
    DataStreamAudioOutput,
)

from livekit_akapulu.call import (
    LIVEKIT_AVATAR_IDENTITY,
    LIVEKIT_AVATAR_NAME,
    SAMPLE_RATE,
    django_origin,
    mint_avatar_token,
    post_akapulu_livekit_session,
    required_env,
)

logger = logging.getLogger("akapulu.livekit.avatar")

_SESSION_TIMEOUT_SECS = 180.0


class AvatarSession(BaseAvatarSession):
    """Send assistant audio to the Akapulu GPU worker over LiveKit DataStream."""

    def __init__(
        self,
        *,
        avatar_id: NotGivenOr[str] = NOT_GIVEN,
        session_id: NotGivenOr[str] = NOT_GIVEN,
        avatar_participant_identity: str = LIVEKIT_AVATAR_IDENTITY,
        avatar_participant_name: str = LIVEKIT_AVATAR_NAME,
        show_ai_label: bool = True,
    ) -> None:
        super().__init__()
        resolved_id = avatar_id if is_given(avatar_id) else os.getenv("AKAPULU_AVATAR_ID")
        if not isinstance(resolved_id, str) or not resolved_id.strip():
            raise RuntimeError("AKAPULU_AVATAR_ID is missing")
        try:
            self._avatar_id = str(uuid.UUID(resolved_id.strip()))
        except ValueError as exc:
            raise RuntimeError("AKAPULU_AVATAR_ID must be a UUID") from exc
        self._api_origin = django_origin()
        if not isinstance(show_ai_label, bool):
            raise RuntimeError("show_ai_label must be a boolean")
        self._show_ai_label = show_ai_label
        self._avatar_participant_identity = avatar_participant_identity
        self._avatar_participant_name = avatar_participant_name
        self._session_id: str | None = None
        if is_given(session_id):
            if not isinstance(session_id, str) or not session_id.strip():
                raise RuntimeError("session_id is missing")
            try:
                self._session_id = str(uuid.UUID(session_id.strip()))
            except ValueError as exc:
                raise RuntimeError("session_id must be a UUID") from exc
        self._http: aiohttp.ClientSession | None = None
        self._datastream_output: DataStreamAudioOutput | None = None
        self._call_ready = asyncio.Event()
        self._ready_emitted = False
        self._closed = False

    @property
    def avatar_identity(self) -> str:
        return self._avatar_participant_identity

    @property
    def provider(self) -> str:
        return "akapulu"

    @property
    def session_id(self) -> str | None:
        return self._session_id

    async def start(
        self,
        agent_session: AgentSession,
        room: rtc.Room,
    ) -> None:
        await super().start(agent_session, room)
        livekit_url = required_env("LIVEKIT_URL")
        livekit_api_key = required_env("LIVEKIT_API_KEY")
        livekit_api_secret = required_env("LIVEKIT_API_SECRET")
        if not (
            livekit_url.startswith("wss://") or livekit_url.startswith("ws://")
        ):
            raise RuntimeError("LIVEKIT_URL must be wss://")
        if not room.name:
            raise RuntimeError("livekit room name is missing")

        self._http = aiohttp.ClientSession()
        reused_session = self._session_id is not None
        if not reused_session:
            try:
                job_ctx = get_job_context()
                local_identity = job_ctx.local_participant_identity
            except RuntimeError:
                if not room.isconnected():
                    raise RuntimeError("failed to get local participant identity")
                local_identity = room.local_participant.identity
            if not isinstance(local_identity, str) or not local_identity:
                raise RuntimeError("local participant identity is missing")

            avatar_token = mint_avatar_token(
                livekit_api_key=livekit_api_key,
                livekit_api_secret=livekit_api_secret,
                room_name=room.name,
                agent_identity=local_identity,
                avatar_identity=self._avatar_participant_identity,
                avatar_name=self._avatar_participant_name,
            )
            self._session_id = await post_akapulu_livekit_session(
                session=self._http,
                api_origin=self._api_origin,
                api_key=required_env("AKAPULU_API_KEY"),
                avatar_id=self._avatar_id,
                show_ai_label=self._show_ai_label,
                room_url=livekit_url,
                room_name=room.name,
                avatar_token=avatar_token,
            )
        logger.info(
            "akapulu livekit session_id=%s api=%s avatar_id=%s reused_session=%s",
            self._session_id,
            self._api_origin,
            self._avatar_id,
            reused_session,
        )

        self._datastream_output = DataStreamAudioOutput(
            room=room,
            destination_identity=self._avatar_participant_identity,
            sample_rate=SAMPLE_RATE,
            wait_remote_track=rtc.TrackKind.KIND_VIDEO,
            wait_playback_start=True,
        )
        agent_session.output.replace_audio_tail(self._datastream_output)

    async def wait_until_call_ready(self, *, timeout: float = _SESSION_TIMEOUT_SECS) -> None:
        """Wait until the Avatar participant has published a video track."""
        if self._ready_emitted:
            return
        if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or timeout <= 0:
            raise RuntimeError(f"akapulu avatar call_is_ready timeout is {timeout!r}")
        if self._room is None:
            raise RuntimeError("akapulu avatar start() was not called")

        try:
            await asyncio.wait_for(self._wait_avatar_video_ready(), timeout=timeout)
        except asyncio.TimeoutError as exc:
            raise TimeoutError(
                f"akapulu avatar call_is_ready was not set within {timeout}s"
            ) from exc

    async def _wait_avatar_video_ready(self) -> None:
        assert self._room is not None
        if self._closed:
            raise RuntimeError("akapulu avatar closed before call_is_ready")
        await utils.wait_for_participant(
            room=self._room,
            identity=self._avatar_participant_identity,
            include_local=True,
        )
        if self._closed:
            raise RuntimeError("akapulu avatar closed before call_is_ready")
        await utils.wait_for_track_publication(
            room=self._room,
            identity=self._avatar_participant_identity,
            kind=rtc.TrackKind.KIND_VIDEO,
            include_local=True,
        )
        if self._closed:
            raise RuntimeError("akapulu avatar closed before call_is_ready")
        if self._ready_emitted:
            return
        self._ready_emitted = True
        self._call_ready.set()
        logger.info("akapulu avatar call_is_ready (Avatar video track published)")

    async def aclose(self) -> None:
        """Release HTTP resources before the LiveKit room disconnects."""
        if self._closed and self._http is None:
            return
        self._closed = True
        self._call_ready.set()
        if self._http is not None and not self._http.closed:
            await self._http.close()
            self._http = None
        self._datastream_output = None
        await super().aclose()