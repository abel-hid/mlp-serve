output "public_ip" {
  description = "Public IP address of the VM."
  value       = azurerm_public_ip.this.ip_address
}

output "ssh_command" {
  description = "Command that opens a shell on the VM."
  value       = "ssh ${var.admin_username}@${azurerm_public_ip.this.ip_address}"
}
