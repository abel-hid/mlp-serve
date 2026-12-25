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

  # Register a resource provider by hand when one is needed, not all of them.
  resource_provider_registrations = "none"
}
