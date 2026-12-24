import numpy as np


def sigmoid(z):
    # Clipping avoids overflow in exp for extreme inputs; sigmoid is flat there anyway.
    return 1.0 / (1.0 + np.exp(-np.clip(z, -500, 500)))


def softmax(z):
    z_shifted = z - np.max(z, axis=1, keepdims=True)
    exp_z = np.exp(z_shifted)
    return exp_z / np.sum(exp_z, axis=1, keepdims=True)


ACTIVATIONS = {"sigmoid": sigmoid, "softmax": softmax}
