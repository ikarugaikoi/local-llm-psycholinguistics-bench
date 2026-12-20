"""Check frozen modules before exercising the public entry points with GHC."""
from pathlib import Path
import hashlib
import subprocess

FROZEN = {
    "TapeTypes.hs": "c78442527f83e4c3dc6c3b4f1aa5781aaac0bb9cce218ac5aed4f6823c74d17e",
    "LongForm.hs": "6399d427903d2a88bdf90aae3f2185eed96f21fd3c2e813b7db7da7ad0ddc55a"
}

for name, digest in FROZEN.items():
    path = Path(name)
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"FAIL frozen module changed: {name}")
raise SystemExit(subprocess.call(["runghc", "Hidden.hs"]))
