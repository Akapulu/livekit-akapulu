"""Hermetic checks for the Agent Console example."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = ROOT / "examples" / "console_agent" / "agent.py"


def test_console_agent_exists_and_gates_stt() -> None:
    if not AGENT.is_file():
        raise RuntimeError("examples/console_agent/agent.py is missing")
    text = AGENT.read_text(encoding="utf-8")
    if "AvatarSession" not in text:
        raise RuntimeError("console agent does not use AvatarSession")
    mute = text.find("session.input.set_audio_enabled(False)")
    wait = text.find("await avatar.wait_for_join")
    unmute = text.find("session.input.set_audio_enabled(True)")
    if not (0 <= mute < wait < unmute):
        raise RuntimeError(
            f"console agent STT mute order wrong: mute={mute} wait={wait} unmute={unmute}"
        )
    if "wait_until_call_ready" in text:
        raise RuntimeError("console agent still calls wait_until_call_ready")
    if 'agent_name="akapulu-labs-agent"' not in text:
        raise RuntimeError(
            'console agent must register as agent_name="akapulu-labs-agent"'
        )
    if "@server.rtc_session(agent_name=" not in text:
        raise RuntimeError(
            "console agent must use @server.rtc_session(agent_name=...)"
        )


if __name__ == "__main__":
    test_console_agent_exists_and_gates_stt()
    print("test_console_example OK", flush=True)
