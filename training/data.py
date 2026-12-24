import csv
from pathlib import Path

import numpy as np

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "data.csv"
SPLIT_SEED = 42
_LABELS = {"B": 0, "M": 1}


def load_dataset(path=DATA_PATH):
    """Return raw features (n, 30) and class indices (n,), 1 = malignant."""
    with open(path, newline="", encoding="utf-8") as file:
        rows = [row for row in csv.reader(file) if row]
    x = np.array([row[2:] for row in rows], dtype=float)
    y = np.array([_LABELS[row[1]] for row in rows])
    return x, y


def split_dataset(x, y, seed=SPLIT_SEED):
    """64/16/20 split.

    Validation drives early stopping, so only the test part is truly held out.
    """
    order = np.random.default_rng(seed).permutation(len(x))
    n_test_start = int(len(x) * 0.8)
    n_valid_start = int(n_test_start * 0.8)
    parts = np.split(order, [n_valid_start, n_test_start])
    return {
        name: (x[idx], y[idx]) for name, idx in zip(("train", "valid", "test"), parts, strict=True)
    }


def fit_scaler(x_train):
    mean = x_train.mean(axis=0)
    std = x_train.std(axis=0)
    std[std == 0] = 1.0
    return mean, std
