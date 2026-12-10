"""Hermetic checks for AvatarSession source (no room / no network)."""

from pathlib import Path

_AVATAR = (
    Path(__file__).resolve().parents[1] / "src" / "livekit_akapulu" / "avatar.py"
).read_text()


def test_avatar_uses_datastream_audio_output() -> None:
    if "DataStreamAudioOutput" not in _AVATAR:
        raise RuntimeError("avatar does not import DataStreamAudioOutput")
    start = _AVATAR.split("async def start(", 1)[1].split(
        "async def wait_until_call_ready(", 1
    )[0]
    if "replace_audio_tail" not in start:
        raise RuntimeError("start does not replace agent audio tail")
    if "wait_remote_track=rtc.TrackKind.KIND_VIDEO" not in start:
        raise RuntimeError("DataStreamAudioOutput does not wait for Avatar video")
    if "wait_playback_start=True" not in start:
        raise RuntimeError("DataStreamAudioOutput does not wait for playback start")


def test_avatar_has_no_websocket_path() -> None:
    forbidden = (
        "QueueAudioOutput",
        "worker_wss",
        "_main_task",
        "ClientWebSocketResponse",
        "_send_pcm",
        "struct.pack",
        'b"A"',
        "SPEAKING_TOPIC",
        "STATUS_TOPIC",
        "_WorkerTransportClosed",
    )
    for token in forbidden:
        if token in _AVATAR:
            raise RuntimeError(f"avatar still references removed websocket path: {token!r}")


def test_avatar_uses_shared_call_helpers() -> None:
    if "mint_avatar_token(" not in _AVATAR:
        raise RuntimeError("avatar does not mint via mint_avatar_token")
    if "post_akapulu_livekit_session(" not in _AVATAR:
        raise RuntimeError("avatar does not connect via post_akapulu_livekit_session")


def test_avatar_uses_session_id_not_landing_name() -> None:
    if "conversation_session_id" in _AVATAR:
        raise RuntimeError("avatar still uses conversation_session_id")
    if "session_id: NotGivenOr[str]" not in _AVATAR:
        raise RuntimeError("avatar missing session_id ctor arg")
    if "api_url: NotGivenOr" in _AVATAR or "api_key: NotGivenOr" in _AVATAR:
        raise RuntimeError("avatar still accepts api_url/api_key ctor args")
    if "livekit_api_key: NotGivenOr" in _AVATAR:
        raise RuntimeError("start still accepts LiveKit secret kwargs")


def test_wait_until_call_ready_waits_for_video_track() -> None:
    wait = _AVATAR.split("async def wait_until_call_ready(", 1)[1].split(
        "async def _wait_avatar_video_ready(", 1
    )[0]
    if "_wait_avatar_video_ready" not in wait:
        raise RuntimeError("wait_until_call_ready does not delegate to video ready wait")
    ready_fn = _AVATAR.split("async def _wait_avatar_video_ready(", 1)[1].split(
        "async def aclose(", 1
    )[0]
    if "wait_for_track_publication" not in ready_fn:
        raise RuntimeError("_wait_avatar_video_ready does not wait for video publication")
    if "KIND_VIDEO" not in ready_fn:
        raise RuntimeError("_wait_avatar_video_ready does not require video kind")
    if "_READY_VIDEO_FRAMES" in _AVATAR:
        raise RuntimeError("avatar still uses multi-frame decode gate")


def test_avatar_aclose_closes_http_only() -> None:
    aclose = _AVATAR.split("async def aclose(self) -> None:", 1)[1]
    if "self._http.close()" not in aclose:
        raise RuntimeError("aclose does not close the HTTP session")
    if "_audio_ws" in aclose:
        raise RuntimeError("aclose still references audio websocket")
    start = _AVATAR.split("async def start(", 1)[1].split(
        "async def wait_until_call_ready(", 1
    )[0]
    if "self._agent_session = agent_session" in start:
        raise RuntimeError(
            "start must not reassign base-owned _agent_session after super().start()"
        )


if __name__ == "__main__":
    test_avatar_uses_datastream_audio_output()
    test_avatar_has_no_websocket_path()
    test_avatar_uses_shared_call_helpers()
    test_avatar_uses_session_id_not_landing_name()
    test_wait_until_call_ready_waits_for_video_track()
    test_avatar_aclose_closes_http_only()
    print("ok")