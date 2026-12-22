"""Fail when backend/requirements*.txt pins a version that the matching .lock file does not contain.

The lock files are generated on Linux with pip-compile (backend/README.md); this check catches a
direct dependency that was changed in requirements.txt without regenerating the lock.
"""

import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent / "backend"
PIN = re.compile(r"^([A-Za-z0-9_.\-]+)==([^\s;#\\]+)", re.MULTILINE)


def pins(text: str) -> dict[str, str]:
    return {name.lower().replace("_", "-"): version for name, version in PIN.findall(text)}


def main() -> int:
    problems = []
    for source, lock in (("requirements.txt", "requirements.lock"), ("requirements-dev.txt", "requirements-dev.lock")):
        wanted = pins((BACKEND / source).read_text(encoding="utf-8"))
        locked = pins((BACKEND / lock).read_text(encoding="utf-8"))
        for name, version in wanted.items():
            if locked.get(name) != version:
                problems.append(f"{source}: {name}=={version}, {lock}: {locked.get(name, 'missing')}")
    for line in problems:
        print(line)
    if problems:
        print("Regenerate the lock files as described in backend/README.md.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
