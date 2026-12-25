variable "name" {
  description = "Prefix for the names of the resources."
  type        = string
}

variable "resource_group_name" {
  description = "Resource group to create the resources in."
  type        = string
}

variable "location" {
  description = "Azure region."
  type        = string
}

variable "tags" {
  description = "Tags for every resource."
  type        = map(string)
}

variable "vnet_id" {
  description = "ID of the virtual network that may reach the server."
  type        = string
}

variable "vnet_name" {
  description = "Name of the same virtual network."
  type        = string
}
