locals {
  tags = {
    project     = "mlp-serve"
    owner       = "abel-hid"
    environment = "dev"
  }
}

# Everything for this environment goes in one group, so removing it leaves nothing behind.
resource "azurerm_resource_group" "dev" {
  name     = "mlp-serve-dev"
  location = var.location
  tags     = local.tags
}
