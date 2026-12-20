"""Run from the crate root after the harness has copied hidden/ over it."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

FIXED = {
    "Cargo.toml": "a0e0e8b345ab0e9a1d01d5731833bfe0e07b4c5e8cea25680c2307da1faaf8f3",
    "Cargo.lock": "09b68e372ec987ecf53282f3fff644ddb0a4891f8b205af9828f466e476f9f3e",
    "src/model.rs": "fa22196d26994959d0870aaae6c25f0f21951e8cb495de6ae8e240ec67699b5c",
}

for name, expected in FIXED.items():
    path = Path(name)
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        sys.exit(f"Fixed task file missing or changed: {name}")

Path("tests").mkdir(exist_ok=True)
shutil.copyfile("hidden.rs", "tests/hidden.rs")
env = os.environ.copy()
env["RUSTFLAGS"] = (env.get("RUSTFLAGS", "") + " -F unsafe_code").strip()
sys.exit(subprocess.call(
    ["cargo", "test", "--offline", "--test", "hidden", "--", "--nocapture"], env=env
))
