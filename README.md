# mlp-serve

A neural network written from scratch in NumPy, being built into a production prediction service. It classifies breast tumours as benign or malignant from 30 measurements (Wisconsin Diagnostic Breast Cancer dataset). It is an engineering demo, not a medical device.

**Status:** the model, the API, its container image, CI/CD and the local GitOps deployment are built. Monitoring and the Azure deployment are not built yet.

## Model v1

| Split | Samples | Accuracy | Malignant recall |
|---|---|---|---|
| Validation (used for early stopping) | 91 | 98.9% | 96.7% |
| Test (never seen in training) | 114 | 97.4% | 97.6% |

## Run it locally

Requires only Docker:

```bash
docker compose up --build        # PostgreSQL, migrations, then the API
```

Set `WEB_CONCURRENCY` to run more than one worker.

Interactive docs are at http://localhost:8000/docs.

| Endpoint | Purpose |
|---|---|
| `POST /v1/predict` | Classify one sample: label, probability, model version |
| `POST /v1/predict/batch` | Classify 1 to 100 samples, stored together or not at all |
| `GET /v1/predictions?limit=20` | Recent predictions, newest first |
| `GET /healthz` | The process is alive |
| `GET /readyz` | The model is loaded and the migrated database answers |
| `GET /metrics` | Prometheus metrics |

Every prediction is stored with its input, model version and latency. If the database is unreachable, predictions return 503 rather than going unrecorded. Logs are JSON, and each line carries the request's `X-Request-ID`.

## Deploy to a local cluster

Requires Docker, [k3d](https://k3d.io) and kubectl. On Windows, run the scripts in Git Bash.

```bash
scripts/cluster-up.sh                       # K3s with Argo CD, which installs the rest from main
kubectl -n argocd get applications -w       # wait until everything is Synced and Healthy
curl http://mlp.localhost:8081/v1/predictions
k3d cluster delete mlp-serve                # remove it, including its data
```

From then on Git is the only way in: a merge to `main` releases an image, commits its tag to `deploy/`, and Argo CD rolls it out within a few minutes. To roll back, `git revert` the "Deploy …" commit through a pull request. Migrations are not reversed, so each one must also work with the previous version of the code.

The database password is committed encrypted with [Sealed Secrets](https://github.com/bitnami-labs/sealed-secrets), and only the matching private key can read it. `cluster-up.sh` restores that key from `sealing-key.local.yaml`, which is not in Git. Without the key, for example in a fork, point the `repoURL` values in `deploy/` at your repo, run `scripts/seal-db-password.sh` once the cluster is up, and commit the result.

## Layout

- `app/`: the FastAPI service
- `app/model/`: inference only, no training code
- `migrations/`: Alembic database migrations
- `training/`, `train.py`: backpropagation, data split and the training command
- `models/`: one `.npz` (weights and normalisation stats) and one `.json` (metadata) per version
- `deploy/`: Kubernetes manifests (Kustomize) and the Argo CD applications
- `scripts/`: create the local cluster, seal the database password

## Develop

Requires Python 3.12 or later and [uv](https://docs.astral.sh/uv/), which installs the exact versions in `uv.lock`. Run the API with auto-reload:

```bash
uv sync --extra dev              # then activate .venv
cp .env.example .env
docker compose up -d --wait db   # PostgreSQL on port 5433
alembic upgrade head             # create the tables
uvicorn app.main:create_app --factory --reload
```

The API tests start a throwaway PostgreSQL container, so Docker must be running. Set `TEST_DATABASE_URL` to use an existing server instead; its tables are emptied.

```bash
pytest --cov=app --cov=training --cov=train
ruff check . && ruff format --check .
python train.py --version v2   # existing versions are never overwritten without --force
```
