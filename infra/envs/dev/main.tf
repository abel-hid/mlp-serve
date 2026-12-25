locals {
  tags = {
    project     = "mlp-serve"
    owner       = "abel-hid"
    environment = "dev"
  }
}

# Made by infra/bootstrap, because the identity that runs this config may only work inside it.
data "azurerm_resource_group" "dev" {
  name = "mlp-serve-dev"
}

module "network" {
  source = "../../modules/network"

  name                = "mlp-serve-dev"
  resource_group_name = data.azurerm_resource_group.dev.name
  location            = data.azurerm_resource_group.dev.location
  tags                = local.tags
  ssh_source_cidr     = var.ssh_source_cidr
}

module "k3s_vm" {
  source = "../../modules/k3s_vm"

  name                = "mlp-serve-dev"
  resource_group_name = data.azurerm_resource_group.dev.name
  location            = data.azurerm_resource_group.dev.location
  tags                = local.tags
  subnet_id           = module.network.node_subnet_id
  dns_label           = "mlp-serve-abel-hid" # also in deploy/overlays/cloud
  vm_size             = var.vm_size
  ssh_public_key      = var.ssh_public_key
  k3s_version         = "v1.34.13+k3s1"
  repo_url            = "https://github.com/abel-hid/mlp-serve.git"
  apps_path           = "deploy/apps-cloud"
}

module "postgres" {
  source = "../../modules/postgres"
  count  = var.managed_postgres ? 1 : 0

  name                = "mlp-serve-dev"
  resource_group_name = data.azurerm_resource_group.dev.name
  location            = data.azurerm_resource_group.dev.location
  tags                = local.tags
  vnet_id             = module.network.vnet_id
  vnet_name           = module.network.vnet_name
}
