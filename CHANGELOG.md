# Changelog

## Unreleased

- `examples/console_agent`: register as `akapulu-labs-agent` so Agent Console
  lists and dispatches the local worker by name (was unnamed auto-dispatch).

## [0.1.20] - 2026-12-22

- Default avatar participant identity and name are `akapulu-avatar-agent`.
- `AvatarSession` and `post_akapulu_livekit_session` accept `conn_options`
  for the live-sessions POST timeout and retries.
- Start log uses a constant message and puts `session_id` and `avatar_id` in
  `extra`.

## [0.1.19] - 2026-12-15

- Drop `wait_until_call_ready`. Callers use base `AvatarSession.wait_for_join`,
  which waits for the Avatar participant and its video track.
- `aclose` only closes the plugin HTTP session and calls the base close. It no
  longer tracks a custom ready event or the DataStream sink.

## [0.1.18] - 2026-12-10

- `AvatarSession` streams assistant audio with LiveKit `DataStreamAudioOutput`
  (`lk.audio_stream`, `lk.clear_buffer`, `lk.playback_finished`,
  `lk.playback_started`). Worker websocket ingest and `QueueAudioOutput`
  forwarding are removed.
- `wait_until_call_ready` waits for the Avatar video track publication only
  (no worker control socket or multi-frame decode gate).
- Package exports: `AvatarSession` is listed first; `SPEAKING_TOPIC` and
  `STATUS_TOPIC` are removed.

## [0.1.17] - 2026-12-02

- `wait_until_call_ready` timeout path requires both `_call_ready` and
  `_ready_emitted`. A deadline cancel mid-`_mark_call_ready` (flag set, event
  not) must raise `TimeoutError` instead of returning success while the
  forwarder is still blocked.

## [0.1.16] - 2026-12-02

- `wait_until_call_ready` only succeeds when `_ready_emitted` is set by
  `_mark_call_ready`. Worker loss still wakes `_call_ready` so the forwarder
  does not hang, but the public wait raises instead of treating that wake as
  a successful start. `_forward_audio` exits on the same non-ready wake.
- Reject `ws://` audio stream URLs when the control socket is `wss://`, so
  assistant speech is not sent in plaintext over a TLS session.

## [0.1.15] - 2026-12-02

- On worker socket loss, connect failure, or video-ready failure, interrupt the
  active reply, finish pending playout, then `AgentSession.shutdown(drain=False)`
  and close the audio queue. Otherwise later replies hang forever on
  `wait_for_playout` with nobody reading `QueueAudioOutput`.
- README: show `agent_session.start` before `wait_until_call_ready` so the room
  is connected when the video watch runs.

## [0.1.14] - 2026-12-01

- On interrupt, report playback position as `min(sent PCM, wall clock since
  playback started)` so chat truncation does not keep unheard send-ahead audio.

## [0.1.13] - 2026-12-01

- On worker task failure, cancel sibling forwarder/recv tasks before transport
  loss handling, and do not wake the idle wait. That path was racing a
  successful `interrupted=False` playout finish into chat history.

## [0.1.12] - 2026-12-01

- Stop writing/clearing base `AvatarSession._agent_session` so `aclose` can
  unsubscribe the conversation listener before the base clears it.

## [0.1.11] - 2026-12-01

- On unexpected worker socket close, interrupt the `AgentSession` speech
  handle (`force=True`) before finishing playout so chat history does not
  keep unheard reply text as a full turn.

## [0.1.10] - 2026-12-01

- Finish outstanding `QueueAudioOutput` playout on interrupt even when no
  audio has been forwarded yet (startup / pre-ready barge-in), so
  `wait_for_playout` cannot hang.
- Treat unexpected worker socket close as transport failure: complete pending
  playout and raise instead of leaving the agent audio sink hung.

## [0.1.9] - 2026-11-29

- Fix browser `call_is_ready` on LiveKit `STATUS_TOPIC`: `_mark_call_ready`
  still sends the worker `call_ready` before `_call_ready.set()`, but
  `_publish_status` now treats body `call_is_ready: true` as ready so the
  browser gate is not stuck on false.

## [0.1.8] - 2026-11-29

- Fix missing Django `call_is_ready_at` on LiveKit calls: send
  `{"type":"call_ready"}` on the audio socket before setting the local
  ready event, and do not cancel the video-watch task when
  `wait_until_call_ready` wins on that event (cancel was aborting the
  send).

## [0.1.7] - 2026-11-28

- Lower `requires-python` to `>=3.10` so `uv add livekit-akapulu` works on
  LiveKit's official `agent-starter-python` template (`>=3.10, <3.15`).

## [0.1.6] - 2026-11-25

- Package README: drop Pipecat cross-references from status topics and wire
  format.

## [0.1.5] - 2026-11-25

- Package README links to `examples/console_agent` use absolute GitHub URLs
  so they work on PyPI.

## [0.1.4] - 2026-11-25

- Wait for `room.isconnected()` before reading `local_participant` during
  avatar video ready (start can race ahead of the agent room connect).
- Always use the Akapulu Labs production API origin (no `AKAPULU_API_URL`
  override).
- `examples/console_agent`: unnamed local worker for Agent Console, Hollis
  default avatar id, Carson voice notes, and a ~10s load note.

## [0.1.3] - 2026-11-21

- `AvatarSession` takes Akapulu and LiveKit credentials from the environment
  only (no `api_key` / `api_url` / LiveKit secret constructor args).
- `AKAPULU_API_KEY` is required only when `start` must POST a new live session.

## [0.1.2] - 2026-11-21

- Rename `conversation_session_id` to `session_id` on `AvatarSession`.
- Rename participant constants to `LIVEKIT_AVATAR_*` / `LIVEKIT_BROWSER_*`.
- Default the Akapulu API origin to production when `AKAPULU_API_URL` is unset.
- Remove the hosted/landing package path; pass `session_id` from
  `create_akapulu_livekit_call` (or a prior live-sessions POST).
- Examples await `wait_until_call_ready` before greeting.

## [0.1.1] - 2026-11-21

- When subscriber `call_is_ready` unlocks after decoded Avatar video frames, send
  `{"type":"call_ready"}` on the private audio socket so the worker can stamp
  Django `call_is_ready_at`.

## [0.1.0] - 2026-11-20

- Initial public release.
- `AvatarSession` LiveKit Agents plugin: mint Avatar JWT, `POST /api/live-sessions/` with `transport=livekit`, worker sockets, 24 kHz PCM, speaking / idle, status and speaking data topics, subscriber `call_is_ready` video gate, hangup `aclose`.
- `create_akapulu_livekit_call` creates a LiveKit room, mints browser and agent tokens, posts the live session, and returns `livekit_url`, `room_name`, `agent_token`, `browser_token`, `session_id`.
- `mint_avatar_token`, `mint_participant_token`, and `post_akapulu_livekit_session` for bots that already have a room.
