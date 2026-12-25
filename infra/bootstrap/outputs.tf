output "budget" {
  description = "Name and monthly amount of the budget."
  value       = "${azurerm_consumption_budget_subscription.monthly.name}: ${azurerm_consumption_budget_subscription.monthly.amount}"
}

output "state_storage_account" {
  description = "Storage account that holds the state of the other configs."
  value       = azurerm_storage_account.state.name
}

output "github_client_ids" {
  description = "Client IDs that the GitHub workflows log in with."
  value       = { for name, identity in azurerm_user_assigned_identity.github : name => identity.client_id }
}
