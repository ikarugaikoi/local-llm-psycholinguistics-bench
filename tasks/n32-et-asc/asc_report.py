"""Convert a reading session to fixations.csv. See README.md for the dialect."""

import sys
from pathlib import Path


def convert(source: Path, destination: Path) -> None:
    raise NotImplementedError("implement ASC to CSV conversion")


if __name__ == "__main__":
    convert(Path(sys.argv[1]), Path("fixations.csv"))
