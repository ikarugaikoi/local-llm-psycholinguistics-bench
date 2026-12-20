"""Extract one first-level COPE on an atlas grid. Usage is in roi/NOTES.md."""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np

COLUMNS = ["subject", "contrast", "atlas", "roi", "n_finite", "mean_cope"]


def extract(subject, contrast, atlas_dir):
    atlas_dir = Path(atlas_dir)
    meta = json.loads((atlas_dir / "grid.json").read_text())
    stem = Path("first_level", subject, contrast + "_cope")
    header = json.loads(stem.with_suffix(".json").read_text())
    image = np.load(stem.with_suffix(".npy"), allow_pickle=False)
    atlas = np.load(atlas_dir / "labels.npy", allow_pickle=False)
    if image.shape != atlas.shape or list(image.shape) != header["shape"]:
        raise ValueError(f"array shape mismatch in {stem}")
    # Early waves were normalized together. Acquisition checks and atlas choice
    # are made by the caller before a group export.
    rows = []
    with (atlas_dir / "regions.tsv").open(encoding="utf-8") as src:
        for region in csv.DictReader(src, delimiter="\t"):
            voxels = image[atlas == int(region["index"])]
            valid = voxels[np.isfinite(voxels)]
            mean = f"{valid.mean(dtype=np.float64):.5f}" if valid.size else "NA"
            rows.append([subject, contrast, meta["release"], region["name"], str(valid.size), mean])
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("subject")
    cli.add_argument("contrast")
    cli.add_argument("atlas_dir")
    args = cli.parse_args()
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(COLUMNS)
    writer.writerows(extract(args.subject, args.contrast, args.atlas_dir))
