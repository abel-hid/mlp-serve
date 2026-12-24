"""From-scratch network: backpropagation, gradient descent, early stopping."""

import numpy as np

from app.model.activations import ACTIVATIONS


def cross_entropy(y_onehot, probs):
    probs = np.clip(probs, 1e-12, 1.0)
    return float(-np.mean(np.sum(y_onehot * np.log(probs), axis=1)))


class DenseLayer:
    def __init__(self, n_inputs, n_outputs, activation, rng):
        limit = np.sqrt(6.0 / n_inputs)  # He uniform
        self.activation = activation
        self.weights = rng.uniform(-limit, limit, size=(n_inputs, n_outputs))
        self.bias = np.zeros((1, n_outputs))

    def forward(self, x):
        self.input = x
        self.output = ACTIVATIONS[self.activation](x @ self.weights + self.bias)
        return self.output

    def backward(self, grad):
        # For softmax with cross-entropy, grad is already d(loss)/dz = p - y.
        if self.activation == "sigmoid":
            grad = grad * self.output * (1.0 - self.output)
        n = len(self.input)
        self.grad_weights = self.input.T @ grad / n
        self.grad_bias = grad.sum(axis=0, keepdims=True) / n
        return grad @ self.weights.T

    def update(self, learning_rate):
        self.weights -= learning_rate * self.grad_weights
        self.bias -= learning_rate * self.grad_bias


class Network:
    def __init__(self, layer_sizes, seed):
        rng = np.random.default_rng(seed)
        n = len(layer_sizes) - 1
        self.layers = [
            DenseLayer(
                layer_sizes[i],
                layer_sizes[i + 1],
                "softmax" if i == n - 1 else "sigmoid",
                rng,
            )
            for i in range(n)
        ]

    def forward(self, x):
        for layer in self.layers:
            x = layer.forward(x)
        return x

    def backward(self, y_onehot, probs):
        grad = probs - y_onehot
        for layer in reversed(self.layers):
            grad = layer.backward(grad)

    def fit(self, x, y, x_valid, y_valid, *, learning_rate, batch_size, epochs, patience, seed):
        """Train on one-hot labels, keep the best validation weights, return the best epoch."""
        rng = np.random.default_rng(seed)
        best_loss, best_epoch, best = float("inf"), 0, None

        for epoch in range(1, epochs + 1):
            order = rng.permutation(len(x))
            for start in range(0, len(x), batch_size):
                batch = order[start : start + batch_size]
                self.backward(y[batch], self.forward(x[batch]))
                for layer in self.layers:
                    layer.update(learning_rate)

            loss = cross_entropy(y_valid, self.forward(x_valid))
            if loss < best_loss:
                best_loss, best_epoch = loss, epoch
                best = [(la.weights.copy(), la.bias.copy()) for la in self.layers]
            elif epoch - best_epoch >= patience:
                break

        if best is None:
            raise RuntimeError("validation loss never became finite")
        for layer, (weights, bias) in zip(self.layers, best, strict=True):
            layer.weights, layer.bias = weights, bias
        return best_epoch
