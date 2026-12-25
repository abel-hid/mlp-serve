# GitHub Actions logs in to Azure with a short-lived token that GitHub signs for each run, so
# no password or key is stored anywhere. Azure only accepts the subjects listed here.

# The environment's resources go in this group. It is made here so that the identities below
# get access to this group alone, not to the whole subscription.
resource "azurerm_resource_group" "dev" {
  name     = "mlp-serve-dev"
  location = var.location
  tags     = merge(local.tags, { environment = "dev" })
}

locals {
  github_identities = {
    # Reads only. Pull requests run code nobody has approved yet.
    plan = {
      group_role = "Reader"
      state_role = "Storage Blob Data Reader"
    }
    # Makes changes, after a person approves the run in the "azure" environment.
    apply = {
      group_role = "Contributor"
      state_role = "Storage Blob Data Contributor"
    }
  }

  github_subjects = {
    pull-request = { identity = "plan", suffix = "pull_request" }
    main         = { identity = "plan", suffix = "ref:refs/heads/main" }
    environment  = { identity = "apply", suffix = "environment:azure" }
  }
}

resource "azurerm_user_assigned_identity" "github" {
  for_each = local.github_identities

  name                = "mlp-serve-github-${each.key}"
  resource_group_name = azurerm_resource_group.state.name
  location            = azurerm_resource_group.state.location
  tags                = local.tags
}

resource "azurerm_federated_identity_credential" "github" {
  for_each = local.github_subjects

  name                      = "github-${each.key}"
  user_assigned_identity_id = azurerm_user_assigned_identity.github[each.value.identity].id
  issuer                    = "https://token.actions.githubusercontent.com"
  audience                  = ["api://AzureADTokenExchange"]
  subject                   = "${var.github_subject}:${each.value.suffix}"
}

resource "azurerm_role_assignment" "github_group" {
  for_each = local.github_identities

  scope                = azurerm_resource_group.dev.id
  role_definition_name = each.value.group_role
  principal_id         = azurerm_user_assigned_identity.github[each.key].principal_id
  principal_type       = "ServicePrincipal"
}

resource "azurerm_role_assignment" "github_state" {
  for_each = local.github_identities

  scope                = azurerm_storage_container.tfstate.id
  role_definition_name = each.value.state_role
  principal_id         = azurerm_user_assigned_identity.github[each.key].principal_id
  principal_type       = "ServicePrincipal"
}
