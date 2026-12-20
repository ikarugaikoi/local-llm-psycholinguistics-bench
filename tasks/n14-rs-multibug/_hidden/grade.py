"""Run from the crate root after the harness has copied hidden/ over it."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

FIXED = {
    "Cargo.toml": "6eb7c6f271a7cacb5d786ef093a69d88b9360f81169b016cf5a3fac0ce6bdd39",
    "Cargo.lock": "3fddc80f6a45514d2f11a35aecaeb080ade4418f9169e10d8479989b0d956ff8",
    "src/model.rs": "9fe2965fd38c9d2aa87dfff790c5fda162f6f9afdc8da22c33fe991502bc2876",
    "src/lib.rs": "cb65e61bdc694261b4711aa95a410da9b6396747e5702279eb9118aa7ebe43d8",
}

for name, expected in FIXED.items():
    path = Path(name)
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        sys.exit(f"Fixed task file missing or changed: {name}")

Path("tests").mkdir(exist_ok=True)
shutil.copyfile("hidden.rs", "tests/hidden.rs")
env = os.environ.copy()
sys.exit(subprocess.call(
    ["cargo", "test", "--offline", "--test", "hidden", "--", "--nocapture"], env=env
))
