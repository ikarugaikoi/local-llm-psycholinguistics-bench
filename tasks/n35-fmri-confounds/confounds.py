"""Select nuisance regressors for one fMRIPrep run."""

from pathlib import Path

import numpy as np


def select_confounds(
    tsv_path: str | Path, json_path: str | Path, strategy: dict
) -> tuple[np.ndarray, list[str], np.ndarray]:
    """Return the design, ordered regressor names and original-row sample mask."""
    raise NotImplementedError("implement select_confounds")
