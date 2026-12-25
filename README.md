# mlp-serve

[![Release](https://github.com/abel-hid/mlp-serve/actions/workflows/release.yml/badge.svg?branch=main)](https://github.com/abel-hid/mlp-serve/actions/workflows/release.yml)

A neural network I wrote from scratch in NumPy, run as a production service: a tested API that deploys itself to Kubernetes on every merge and is monitored with Prometheus and Grafana.

- **Merge to running within minutes**, with no manual step: tests, image build, security scan, then a GitOps rollout.
- **No failed requests during a rollout:** 11,569 sent while the pods were being replaced.
- **259 requests per second at 170 ms p95** in a [local load test](#load-test), each one saved to PostgreSQL.

```mermaid
flowchart LR
    pr[Pull request] -->|merge| actions[GitHub Actions<br/>test, build, scan]
    actions -->|commit new tag| git[deploy/ in Git]
    actions -->|push image| ghcr[GitHub Container<br/>Registry]
    git -->|watched by| argo
    ghcr -.->|pulled by| api
    subgraph cluster [K3s cluster]
        argo[Argo CD] -->|migrate, roll out| api[API pods<br/>FastAPI + model]
        api <--> db[(PostgreSQL)]
        api -->|metrics| prom[Prometheus] --> grafana[Grafana]
    end
```

![Grafana dashboard during a load test: request rate, latency, predictions by class, CPU and memory](docs/dashboard.png)

The model classifies breast tumours as benign or malignant from 30 measurements (Wisconsin Diagnostic Breast Cancer dataset). It is an engineering demo, not a medical device.

The same manifests have also run [on Azure over HTTPS](#on-azure). The numbers above are from a local cluster.

## Tech

| Area | Tools |
|---|---|
| App | Python, NumPy, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL |
| CI/CD | GitHub Actions, pytest, Ruff, Docker, Trivy, GitHub Container Registry |
| Kubernetes | K3s, Argo CD, Kustomize, Sealed Secrets, CloudNativePG, Traefik |
| Observability | Prometheus, Grafana, k6 |
| Infrastructure | Terraform, Azure, cloud-init, cert-manager, GitHub OIDC, TFLint |

## Decisions

- **Argo CD pulls; CI never touches the cluster.** GitHub holds no cluster credentials, every deployment is a commit, and a rollback is a `git revert`.
- **Kustomize for my own manifests.** One service needs plain YAML with small differences between environments, not a templating language. Helm is used only for the third-party monitoring chart.
- **Sealed Secrets.** Passwords live in Git next to what uses them, but encrypted, so a cluster can be rebuilt from the repo and one private key.
- **Scan before publishing.** An image with a critical vulnerability never reaches the registry.
- **Refuse rather than lose data.** If the database is down, a prediction returns 503 instead of an answer that was never recorded.
- **Terraform state is remote and locked.** It is kept in Azure Storage with older versions, and a second run is refused while one is working.
- **GitHub holds no Azure password.** Each run gets a short-lived login. Pull requests can only read, and the login that makes changes works only from `main`, after approval, inside one resource group.
- **Migrations run before the new pods.** If one fails, the sync stops and the old version keeps serving.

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

Every prediction is stored with its input, model version and latency. Logs are JSON, and each line carries the request's `X-Request-ID`.

## Deploy to a local cluster

Requires Docker, [k3d](https://k3d.io) and kubectl. On Windows, run the scripts in Git Bash.

```bash
scripts/cluster-up.sh                       # K3s with Argo CD, which installs the rest from main
kubectl -n argocd get applications -w       # wait until everything is Synced and Healthy
curl http://mlp.localhost:8081/v1/predictions
k3d cluster delete mlp-serve                # remove it, including its data
```

From then on Git is the only way in: a merge to `main` releases an image, commits its tag to `deploy/`, and Argo CD rolls it out within a few minutes. To roll back, `git revert` the "Deploy …" commit through a pull request. Migrations are not reversed, so each one must also work with the previous version of the code.

The database and Grafana passwords are committed encrypted with [Sealed Secrets](https://github.com/bitnami-labs/sealed-secrets), and only the matching private key can read them. `cluster-up.sh` restores that key from `sealing-key.local.yaml`, which is not in Git. Without the key, for example in a fork, point the `repoURL` values in `deploy/` at your repo, run `scripts/seal-secrets.sh` once the cluster is up, and commit the result.

## Monitoring

Argo CD also installs Prometheus and Grafana on the local cluster. The dashboard is at http://grafana.localhost:8081/d/mlp-serve and needs no login to view. It shows request rate, error rate, latency, predictions by class, and CPU and memory per pod.

Two alerts are defined in `deploy/monitoring/alerts.yaml`: more than 5% of requests failing for five minutes, and a pod restarting more than once in 15 minutes. They show in Grafana and Prometheus, but nothing sends notifications.

### Load test

| Requests per second | p95 latency | Failed |
|---|---|---|
| 259 | 170 ms | 0 of 15,574 |

Measured on 25 December 2026 with 20 concurrent clients for 60 seconds, against two API pods on a single-node K3s cluster on a 12-core laptop that also ran the load generator. Every request writes to PostgreSQL. The pods' CPU limits were not in force, because K3s turns them off on cgroup v1, so expect lower numbers where they are.

Repeat it with [k6](https://k6.io): `k6 run load/predict.js`

## On Azure

`infra/` describes the cloud version in Terraform: a network, a firewall and one VM that installs K3s and Argo CD on first boot. Argo CD then deploys `deploy/overlays/cloud`, a smaller version of the same app, with a Let's Encrypt certificate.

![The API documentation served over HTTPS from the Azure VM](docs/azure-live.png)

**What has been run.** On 25 December 2026 the startup script and manifests ran on an existing Azure VM (2 vCPUs, 4 GB). The site answered over HTTPS 163 seconds after the script started. Terraform created the budget alert, the state storage and the GitHub logins. The VM itself has only been planned, to avoid the cost, so there is no live link.

**How a change is made**

1. A pull request runs format, validation, lint and security checks, and [gets the plan as a comment](https://github.com/abel-hid/mlp-serve/pull/10).
2. After the merge, the "Infra apply" workflow is started by hand. It shows the plan again and waits for approval.
3. "Infra destroy" removes everything in the same way.

**From your own computer**, with Terraform, the Azure CLI and `az login`:

```bash
terraform -chdir=infra/bootstrap init     # once: budget, state storage, GitHub logins
terraform -chdir=infra/bootstrap apply    # needs ARM_SUBSCRIPTION_ID
cp infra/envs/dev/terraform.tfvars.example infra/envs/dev/terraform.tfvars   # then edit it
make up                                   # or scripts/cloud-up.sh
make down                                 # or scripts/cloud-down.sh
```

In a fork, also change the storage account in `infra/envs/dev/backend.tf`, the GitHub subject in `infra/bootstrap/variables.tf`, the DNS name, and the `repoURL` values in `deploy/`.

**Cost.** The VM, disk and IP address come to about $0.05 an hour. A budget alert emails the owner, and the VM is stopped every night at 23:00 UTC, but only `make down` ends all of the cost.

## Layout

- `app/`: the FastAPI service
- `app/model/`: inference only, no training code
- `migrations/`: Alembic database migrations
- `training/`, `train.py`: backpropagation, data split and the training command
- `models/`: one `.npz` (weights and normalisation stats) and one `.json` (metadata) per version
- `deploy/`: Kubernetes manifests (Kustomize) and the Argo CD applications
- `infra/`: Terraform for Azure: `bootstrap/` (run once), `modules/` and `envs/dev/`
- `load/`: the k6 load test
- `docs/`: images for this page
- `scripts/`: create the local cluster, seal the passwords, create and delete the Azure environment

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
