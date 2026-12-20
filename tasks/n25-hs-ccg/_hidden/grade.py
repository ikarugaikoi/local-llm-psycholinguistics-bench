"""Check frozen modules before exercising the public entry points with GHC."""
from pathlib import Path
import hashlib
import subprocess

FROZEN = {
    "Grammar.hs": "30ee9e2035a888d36ba10194f2c863beaf72d212086f70b25306eeec014f6377"
}

for name, digest in FROZEN.items():
    path = Path(name)
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"FAIL frozen module changed: {name}")
raise SystemExit(subprocess.call(["runghc", "Hidden.hs"]))
