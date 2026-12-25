output "resource_group" {
  description = "Resource group that holds this environment."
  value       = azurerm_resource_group.dev.name
}
