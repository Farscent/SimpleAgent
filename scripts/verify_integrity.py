"""Read-only verification of the user's original notebook."""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "Building AI Agents from Scratch - Weather Agent Daily Dish.ipynb"
EXPECTED = "0a5596757d250516659a9d58c59b22975c04ffb86d398aecbf4e1936f1bf5899"


def verify():
    actual = hashlib.sha256(ORIGINAL.read_bytes()).hexdigest()
    if actual != EXPECTED:
        raise AssertionError("Original notebook checksum changed")
    print("Original notebook verified unchanged. SHA-256:", actual)
    return actual


if __name__ == "__main__":
    verify()
