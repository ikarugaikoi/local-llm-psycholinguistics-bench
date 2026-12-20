"""Run from the crate root after the harness has copied hidden/ over it."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

FIXED = {
    "Cargo.toml": "a5e988ea3ce0fcfae94d7e2825734bf78a29cbd380fef1b1bc538d696fb9973a",
    "Cargo.lock": "12cee85462d716b2d31fe86e09b70b86a2c882e092ad55fb0ab1839141289f31",
    "src/model.rs": "afd1c58b4419f8b71185c026c049f9121ca8faf6abc3c23d5e4231b20933d3dc",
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
