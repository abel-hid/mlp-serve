"""The 30 inputs, in the column order of the WDBC dataset. Order matters."""

_MEASUREMENTS = (
    "radius",
    "texture",
    "perimeter",
    "area",
    "smoothness",
    "compactness",
    "concavity",
    "concave_points",
    "symmetry",
    "fractal_dimension",
)
_STATISTICS = ("mean", "se", "worst")

FEATURE_NAMES = tuple(f"{m}_{s}" for s in _STATISTICS for m in _MEASUREMENTS)

# Index in this tuple is the index of the class in the softmax output.
CLASS_NAMES = ("benign", "malignant")
