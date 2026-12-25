#!/usr/bin/env bash
# Delete the Azure environment, including its database. Terraform asks before it starts.
set -euo pipefail
cd "$(dirname "$0")/../infra/envs/dev"
ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)
export ARM_SUBSCRIPTION_ID

terraform init -input=false >/dev/null
terraform destroy

left=$(az resource list --resource-group mlp-serve-dev --query 'length(@)' -o tsv)
echo "Resources left in mlp-serve-dev: $left"
[ "$left" = 0 ]
