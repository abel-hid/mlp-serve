output "vnet_id" {
  description = "ID of the virtual network."
  value       = azurerm_virtual_network.this.id
}

output "vnet_name" {
  description = "Name of the virtual network."
  value       = azurerm_virtual_network.this.name
}

# Read from the association, so a VM is only created once the firewall is in place.
output "node_subnet_id" {
  description = "ID of the subnet for the K3s VM."
  value       = azurerm_subnet_network_security_group_association.nodes.subnet_id
}
