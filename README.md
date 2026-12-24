# mlp-serve

A neural network written from scratch in NumPy, being built into a production prediction service. It classifies breast tumours as benign or malignant from 30 measurements (Wisconsin Diagnostic Breast Cancer dataset). It is an engineering demo, not a medical device.

**Status:** the model is packaged and tested. The API, CI/CD and deployment are not built yet.

## Model v1

| Split | Samples | Accuracy | Malignant recall |
|---|---|---|---|
| Validation (used for early stopping) | 91 | 98.9% | 96.7% |
| Test (never seen in training) | 114 | 97.4% | 97.6% |

## Layout

- `app/model/`: inference only, no training code
- `training/`, `train.py`: backpropagation, data split and the training command
- `models/`: one `.npz` (weights and normalisation stats) and one `.json` (metadata) per version

## Develop

Requires Python 3.12 or later. Activate a virtual environment, then:

```bash
pip install -e ".[dev]"
pytest --cov=app --cov=training --cov=train
ruff check . && ruff format --check .
python train.py --version v2   # existing versions are never overwritten without --force
```
