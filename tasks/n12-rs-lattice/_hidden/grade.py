"""Run from the crate root after the harness has copied hidden/ over it."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys

FIXED = {
    "Cargo.toml": "d66b20614e61a462c881d2ff23b9ef105a237e99ec42735180afcd461f65b718",
    "Cargo.lock": "b15b8d4b0a5c1c7eedf93de056dcdcfc7e532eb6105534d4b15cfc2cf1fd8c04",
    "src/model.rs": "2858afc2cfbcdd3f730be753089a8dcb89ff1728468b1ac2d0b8ff217babff58",
    "data/lexicon.tsv": "13c3d6ed077e6f3467f444ac6696304afe4a284b37e02089b4fdc327f751ce46",
    "data/connection.tsv": "a2bf30e4075acd6dfbadc0be64082f1777aff00ea90cd0b885597af5fe80396c",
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
