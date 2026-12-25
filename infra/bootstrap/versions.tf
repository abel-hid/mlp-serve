terraform {
  required_version = "~> 1.10"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }

    random = {
      source  = "hashicorp/random"
      version = "~> 3.7"
    }
  }
}

# The subscription comes from ARM_SUBSCRIPTION_ID, so its ID stays out of Git.
provider "azurerm" {
  features {}

  # The state storage account refuses account keys, so sign in with Entra ID.
  storage_use_azuread = true

  # Register only what is used, not everything.
  resource_provider_registrations = "none"
  resource_providers_to_register  = ["Microsoft.ManagedIdentity", "Microsoft.DevTestLab"]
}
