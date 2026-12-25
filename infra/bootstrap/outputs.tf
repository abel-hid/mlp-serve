output "budget" {
  description = "Name and monthly amount of the budget."
  value       = "${azurerm_consumption_budget_subscription.monthly.name}: ${azurerm_consumption_budget_subscription.monthly.amount}"
}
