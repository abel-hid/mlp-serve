terraform {
  required_version = "~> 1.10"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }
  }
}

# The subscription comes from ARM_SUBSCRIPTION_ID, so its ID stays out of Git.
provider "azurerm" {
  features {}

  resource_provider_registrations = "none"
}
