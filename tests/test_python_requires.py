"""Keep requires-python aligned with LiveKit's agent-starter-python template."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYPROJECT = ROOT / "pyproject.toml"


def test_requires_python_allows_livekit_starter_310() -> None:
    if not PYPROJECT.is_file():
        raise RuntimeError("pyproject.toml is missing")
    text = PYPROJECT.read_text(encoding="utf-8")
    match = re.search(
        r'(?m)^requires-python\s*=\s*["\']([^"\']+)["\']\s*$',
        text,
    )
    if match is None:
        raise RuntimeError("pyproject.toml missing requires-python")
    requires = match.group(1).strip()
    # livekit-examples/agent-starter-python allows >=3.10. Reject floors above 3.10.
    floor = re.match(r">=\s*3\.(\d+)", requires)
    if floor is None or int(floor.group(1)) > 10:
        raise RuntimeError(
            f"requires-python={requires!r} rejects Python 3.10; "
            "LiveKit agent-starter-python allows >=3.10"
        )


if __name__ == "__main__":
    test_requires_python_allows_livekit_starter_310()
    print("test_python_requires OK", flush=True)
