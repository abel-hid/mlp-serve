#!/usr/bin/env bash
# Create the local cluster and hand it to Argo CD. Needs Docker, k3d and kubectl.
set -euo pipefail
cd "$(dirname "$0")/.."
kube() { kubectl --context k3d-mlp-serve "$@"; }

k3d cluster create --config deploy/k3d.yaml

# Reuse the sealing key from an earlier cluster, so the committed secrets still decrypt.
if [ -f sealing-key.local.yaml ]; then
  kube create -f sealing-key.local.yaml
fi

kube apply --server-side -k deploy/argocd
kube -n argocd rollout status deployment/argocd-repo-server --timeout=5m
kube apply -f deploy/root.yaml

echo "Argo CD is syncing. Watch it with: kubectl -n argocd get applications -w"
