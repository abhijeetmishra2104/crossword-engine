"""Proof that the player did not change between rounds."""

import hashlib
from pathlib import Path


def fingerprint(folder: Path = Path(__file__).parent) -> str:
    """sha256 of the bytes of every .py file of the player, taken in name order."""
    digest = hashlib.sha256()
    for path in sorted(folder.glob("*.py")):
        digest.update(path.read_bytes())
    return digest.hexdigest()
