output "resource_group" {
  description = "Resource group that holds this environment."
  value       = data.azurerm_resource_group.dev.name
}

output "public_ip" {
  description = "Public IP address of the K3s VM."
  value       = module.k3s_vm.public_ip
}

output "url" {
  description = "Address of the API documentation."
  value       = "https://${module.k3s_vm.hostname}/docs"
}

output "ssh_command" {
  description = "Command that opens a shell on the VM."
  value       = module.k3s_vm.ssh_command
}

output "database_url" {
  description = "Connection string for the managed database, when it is on."
  value       = one(module.postgres[*].database_url)
  sensitive   = true
}
