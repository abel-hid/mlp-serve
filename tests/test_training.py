import numpy as np
import pytest

import train
from app.model import Classifier
from training.network import Network, cross_entropy


def test_backpropagation_matches_numerical_gradient():
    rng = np.random.default_rng(0)
    x, y = rng.normal(size=(5, 4)), np.eye(2)[[0, 1, 1, 0, 1]]
    network = Network([4, 3, 3, 2], seed=0)
    network.backward(y, network.forward(x))

    eps = 1e-6
    for layer in network.layers:
        for param, grad in ((layer.weights, layer.grad_weights), (layer.bias, layer.grad_bias)):
            for idx in np.ndindex(param.shape):
                original = param[idx]
                param[idx] = original + eps
                up = cross_entropy(y, network.forward(x))
                param[idx] = original - eps
                down = cross_entropy(y, network.forward(x))
                param[idx] = original
                assert grad[idx] == pytest.approx((up - down) / (2 * eps), abs=1e-6)


def test_train_writes_a_loadable_artifact_and_protects_it(tmp_path):
    argv = ["--version", "vtest", "--epochs", "2", "--out-dir", str(tmp_path)]
    train.main(argv)
    assert Classifier.load(tmp_path / "model-vtest.npz").version == "vtest"
    with pytest.raises(SystemExit):
        train.main(argv)
