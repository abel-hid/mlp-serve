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

variable "ssh_source_cidr" {
  description = "Addresses allowed to connect with SSH."
  type        = string
  sensitive   = true
}
