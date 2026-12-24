import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from app.model import FEATURE_NAMES, Classifier
from app.model.activations import sigmoid, softmax
from training.data import load_dataset, split_dataset

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "model-v1.npz"


@pytest.fixture(scope="module")
def classifier():
    return Classifier.load(MODEL_PATH)


@pytest.fixture(scope="module")
def splits():
    return split_dataset(*load_dataset())


def test_softmax_rows_sum_to_one_even_for_large_values():
    out = softmax(np.array([[1.0, 2.0], [1000.0, -1000.0], [0.0, 0.0]]))
    np.testing.assert_allclose(out.sum(axis=1), 1.0)


def test_sigmoid_does_not_overflow():
    with np.errstate(over="raise"):
        np.testing.assert_allclose(sigmoid(np.array([-1e6, 0.0, 1e6])), [0, 0.5, 1], atol=1e-12)


def test_feature_names_are_unique():
    assert len(set(FEATURE_NAMES)) == 30


def test_output_shape_and_probabilities(classifier, splits):
    x, _ = splits["test"]
    probs = classifier.predict_proba(x)
    assert probs.shape == (len(x), 2)
    np.testing.assert_allclose(probs.sum(axis=1), 1.0)


def test_fixed_input_gives_known_output(classifier):
    # The first two dataset rows with known, opposite diagnoses.
    x, y = load_dataset()
    rows = x[[np.flatnonzero(y == 1)[0], np.flatnonzero(y == 0)[0]]]
    first = classifier.predict(rows)
    assert [p.label for p in first] == ["malignant", "benign"]
    assert first == classifier.predict(rows)
    assert all(0.5 <= p.probability <= 1 for p in first)


@pytest.mark.parametrize(("split", "key"), [("valid", "validation"), ("test", "test")])
def test_saved_model_reaches_recorded_accuracy(classifier, splits, split, key):
    x, y = splits[split]
    accuracy = np.mean(classifier.predict_proba(x).argmax(axis=1) == y)
    assert accuracy == pytest.approx(classifier.metadata[key]["accuracy"])


def test_splits_do_not_overlap():
    ids = np.arange(569)
    parts = split_dataset(ids, ids)
    joined = np.concatenate([part[0] for part in parts.values()])
    assert sorted(joined) == list(ids)


@pytest.mark.parametrize("bad", [np.zeros(30), np.zeros((1, 29)), np.full((1, 30), np.nan)])
def test_bad_input_is_rejected(classifier, bad):
    with pytest.raises(ValueError):
        classifier.predict_proba(bad)


def test_serving_package_does_not_import_training():
    code = (
        "import sys, app.model; sys.exit(any(m.split('.')[0] == 'training' for m in sys.modules))"
    )
    assert subprocess.run([sys.executable, "-c", code], cwd=ROOT).returncode == 0
