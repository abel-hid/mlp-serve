#!/usr/bin/env bash
# Generate a database password and encrypt it for the running cluster. Needs kubeseal.
# Commit the result. Run it once per sealing key: an existing database keeps its old password.
set -euo pipefail
cd "$(dirname "$0")/.."
kube() { kubectl --context k3d-mlp-serve "$@"; }
out=deploy/overlays/local/db-credentials.yaml

kube -n kube-system rollout status deployment/sealed-secrets-controller --timeout=5m
# The plain secret only ever exists in this shell and in the pipe to kubeseal.
sealed=$(kubeseal --context k3d-mlp-serve --format yaml <<YAML
apiVersion: v1
kind: Secret
metadata:
  name: mlp-db-credentials
  namespace: mlp-serve
type: kubernetes.io/basic-auth
stringData:
  username: mlp
  password: $(openssl rand -hex 24)
YAML
)
printf '%s\n' "$sealed" > "$out"

# Back up the private sealing key. It is ignored by Git: anyone who has it can read the secrets.
kube -n kube-system get secret -l sealedsecrets.bitnami.com/sealed-secrets-key -o yaml \
  > sealing-key.local.yaml
echo "Wrote $out (commit it) and sealing-key.local.yaml (keep it private)."
