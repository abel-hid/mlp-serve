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

variable "subnet_id" {
  description = "Subnet for the VM."
  type        = string
}

variable "dns_label" {
  description = "First part of the free <label>.<region>.cloudapp.azure.com address."
  type        = string
}

variable "vm_size" {
  description = "Azure VM size."
  type        = string
}

variable "disk_size_gb" {
  description = "Size of the system disk, which also holds the database."
  type        = number
  default     = 32
}

variable "admin_username" {
  description = "Login name on the VM."
  type        = string
  default     = "azureuser"
}

variable "ssh_public_key" {
  description = "Public SSH key that may log in. Password login is off."
  type        = string
}

variable "k3s_version" {
  description = "K3s release to install. Keep it the same as deploy/k3d.yaml."
  type        = string
}

variable "repo_url" {
  description = "Git repository Argo CD deploys from."
  type        = string
}

variable "repo_revision" {
  description = "Branch or tag Argo CD follows."
  type        = string
  default     = "main"
}

variable "argocd_path" {
  description = "Folder in the repository with the Argo CD install."
  type        = string
  default     = "deploy/argocd"
}

variable "apps_path" {
  description = "Folder in the repository with the Argo CD applications for this cluster."
  type        = string
}

variable "shutdown_time" {
  description = "Time the VM is stopped every night, in UTC, as HHMM."
  type        = string
  default     = "2300"

  validation {
    condition     = can(regex("^([01][0-9]|2[0-3])[0-5][0-9]$", var.shutdown_time))
    error_message = "Use HHMM in 24-hour time, such as 2300."
  }
}
