# State lives in the storage account made by infra/bootstrap. Terraform takes a lease on the
# blob while it works, so two runs can't change the same state at once.
terraform {
  backend "azurerm" {
    resource_group_name  = "mlp-serve-tfstate"
    storage_account_name = "mlpservetf4e85va2v"
    container_name       = "tfstate"
    key                  = "dev.tfstate"
    use_azuread_auth     = true
  }
}
