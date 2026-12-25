#!/usr/bin/env bash
# Generate the passwords and encrypt them for the running cluster. Needs kubeseal.
#   scripts/seal-secrets.sh              all secrets
#   scripts/seal-secrets.sh grafana      only one of: database, grafana
# Commit the result. A database that already exists keeps its old password, so only seal the
# database password for a new cluster.
set -euo pipefail
cd "$(dirname "$0")/.."
kube() { kubectl --context k3d-mlp-serve "$@"; }

# seal <name> <namespace> <type> <user key> <user> <password key> <file>
seal() {
  local sealed
  # The plain secret only ever exists in this shell and on its way to kubeseal.
  sealed=$(kubeseal --context k3d-mlp-serve --format yaml <<YAML
apiVersion: v1
kind: Secret
metadata:
  name: $1
  namespace: $2
type: $3
stringData:
  $4: $5
  $6: $(openssl rand -hex 24)
YAML
)
  printf '%s\n' "$sealed" > "$7"
  echo "Wrote $7"
}

kube -n kube-system rollout status deployment/sealed-secrets-controller --timeout=5m

what=${1:-all}
case $what in all | database | grafana) ;; *) echo "unknown secret: $what" >&2; exit 1 ;; esac
if [ "$what" != grafana ]; then
  seal mlp-db-credentials mlp-serve kubernetes.io/basic-auth username mlp password \
    deploy/overlays/local/db-credentials.yaml
fi
if [ "$what" != database ]; then
  seal grafana-admin monitoring Opaque admin-user admin admin-password \
    deploy/monitoring/grafana-admin.yaml
fi

# Back up the private sealing key. It is ignored by Git: anyone who has it can read the secrets.
kube -n kube-system get secret -l sealedsecrets.bitnami.com/sealed-secrets-key -o yaml \
  > sealing-key.local.yaml
echo "Backed up the sealing key to sealing-key.local.yaml (keep it private)."
