#!/usr/bin/env bash
# Create the Azure environment and wait until the site answers. Needs Terraform and `az login`.
# It costs money until scripts/cloud-down.sh has run.
set -euo pipefail
cd "$(dirname "$0")/../infra/envs/dev"
ARM_SUBSCRIPTION_ID=$(az account show --query id -o tsv)
export ARM_SUBSCRIPTION_ID

plan=$(mktemp)
trap 'rm -f "$plan"' EXIT # a saved plan holds private values
terraform init -input=false >/dev/null
terraform plan -input=false -out="$plan"

echo
read -r -p "Create this? A running VM costs about \$0.05 an hour. Type yes: " answer
[ "$answer" = yes ] || { echo "Nothing was created."; exit 1; }

start=$SECONDS
terraform apply -input=false "$plan"
url=$(terraform output -raw url)
echo "Waiting for $url"
until curl -fs -m 5 -o /dev/null "$url"; do
  if [ $((SECONDS - start)) -gt 1200 ]; then
    echo "Not up after 20 minutes. Look at /var/log/cloud-init-output.log on the VM." >&2
    exit 1
  fi
  sleep 5
done
echo "Live after $((SECONDS - start)) seconds: $url"
