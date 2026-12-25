data "azurerm_client_config" "current" {}

locals {
  tags = {
    project = "mlp-serve"
    owner   = "abel-hid"
  }
}

resource "azurerm_resource_group" "state" {
  name     = "mlp-serve-tfstate"
  location = var.location
  tags     = local.tags
}

# Storage account names are unique across all of Azure.
resource "random_string" "suffix" {
  length  = 8
  upper   = false
  special = false
}

resource "azurerm_storage_account" "state" {
  name                = "mlpservetf${random_string.suffix.result}"
  resource_group_name = azurerm_resource_group.state.name
  location            = azurerm_resource_group.state.location
  tags                = local.tags

  account_tier             = "Standard"
  account_replication_type = "LRS"

  # State can hold secrets: no anonymous access, and logins instead of account keys.
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false
  min_tls_version                 = "TLS1_2"

  # Every write keeps the previous state, so a bad one can be rolled back.
  blob_properties {
    versioning_enabled = true

    delete_retention_policy {
      days = 30
    }

    container_delete_retention_policy {
      days = 30
    }
  }

  lifecycle {
    prevent_destroy = true
  }
}

resource "azurerm_storage_container" "tfstate" {
  name                  = "tfstate"
  storage_account_id    = azurerm_storage_account.state.id
  container_access_type = "private"

  lifecycle {
    prevent_destroy = true
  }
}

# Being the subscription's owner doesn't give access to the data inside storage.
resource "azurerm_role_assignment" "state_writer" {
  scope                = azurerm_storage_account.state.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = data.azurerm_client_config.current.object_id
}
