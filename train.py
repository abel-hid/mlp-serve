"""Rebuild a model artifact: python train.py --version v1"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from app.model import CLASS_NAMES, FEATURE_NAMES, Classifier
from training.data import DATA_PATH, SPLIT_SEED, fit_scaler, load_dataset, split_dataset
from training.network import Network


def evaluate(classifier, x, y):
    predicted = classifier.predict_proba(x).argmax(axis=1)
    malignant = y == 1
    return {
        "samples": len(y),
        "accuracy": float(np.mean(predicted == y)),
        "malignant_recall": float(np.mean(predicted[malignant] == 1)),
    }


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True, help="for example v1")
    parser.add_argument("--data", type=Path, default=DATA_PATH)
    parser.add_argument("--out-dir", type=Path, default=Path("models"))
    parser.add_argument("--layers", type=int, nargs="+", default=[24, 24])
    parser.add_argument("--epochs", type=int, default=500)
    parser.add_argument("--patience", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--learning-rate", type=float, default=0.0314)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--force", action="store_true", help="overwrite this version")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    path = args.out_dir / f"model-{args.version}.npz"
    if path.exists() and not args.force:
        raise SystemExit(f"{path} exists: choose a new version or pass --force")

    splits = split_dataset(*load_dataset(args.data))
    mean, std = fit_scaler(splits["train"][0])
    onehot = np.eye(len(CLASS_NAMES))
    x_train, x_valid = ((splits[s][0] - mean) / std for s in ("train", "valid"))
    y_train, y_valid = (onehot[splits[s][1]] for s in ("train", "valid"))

    network = Network([len(FEATURE_NAMES), *args.layers, len(CLASS_NAMES)], args.seed)
    best_epoch = network.fit(
        x_train,
        y_train,
        x_valid,
        y_valid,
        learning_rate=args.learning_rate,
        batch_size=args.batch_size,
        epochs=args.epochs,
        patience=args.patience,
        seed=args.seed,
    )

    arrays = {"mean": mean, "std": std}
    arrays["activations"] = np.array([layer.activation for layer in network.layers])
    for i, layer in enumerate(network.layers):
        arrays[f"W{i}"], arrays[f"b{i}"] = layer.weights, layer.bias

    metadata = {
        "version": args.version,
        "trained_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "hidden_layers": args.layers,
        "learning_rate": args.learning_rate,
        "batch_size": args.batch_size,
        "seed": args.seed,
        "split_seed": SPLIT_SEED,
        "best_epoch": best_epoch,
    }
    # Score through the serving class, so the recorded numbers describe what is served.
    classifier = Classifier(
        [la.weights for la in network.layers],
        [la.bias for la in network.layers],
        [la.activation for la in network.layers],
        mean,
        std,
        metadata,
    )
    metadata["validation"] = evaluate(classifier, *splits["valid"])
    metadata["test"] = evaluate(classifier, *splits["test"])

    args.out_dir.mkdir(parents=True, exist_ok=True)
    np.savez(path, **arrays)
    text = json.dumps(metadata, indent=2) + "\n"
    path.with_suffix(".json").write_text(text, encoding="utf-8")
    print(f"saved {path}\n{text}")


if __name__ == "__main__":
    main()
