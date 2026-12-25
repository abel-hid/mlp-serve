variable "location" {
  description = "Azure region. The student subscription allows only these five."
  type        = string
  default     = "polandcentral"

  validation {
    condition = contains(
      ["polandcentral", "italynorth", "switzerlandnorth", "norwayeast", "germanywestcentral"],
      var.location,
    )
    error_message = "The subscription's policy doesn't allow this region."
  }
}

variable "ssh_source_cidr" {
  description = "Your own public IP address as a CIDR, such as 203.0.113.7/32. Only it can use SSH."
  type        = string

  validation {
    condition     = can(cidrhost(var.ssh_source_cidr, 0)) && try(tonumber(split("/", var.ssh_source_cidr)[1]) >= 24, false)
    error_message = "Use a valid CIDR no wider than /24. SSH must not be open to the internet."
  }
}

variable "ssh_public_key" {
  description = "Public SSH key for the VM. Azure accepts RSA and Ed25519 keys."
  type        = string

  validation {
    condition     = can(regex("^ssh-(rsa|ed25519) ", var.ssh_public_key))
    error_message = "Use an ssh-rsa or ssh-ed25519 public key."
  }
}

variable "vm_size" {
  description = "VM size. The list keeps an expensive size from being picked by mistake."
  type        = string
  default     = "Standard_B2als_v2"

  validation {
    condition     = contains(["Standard_B2ats_v2", "Standard_B2als_v2", "Standard_B2as_v2"], var.vm_size)
    error_message = "Use Standard_B2ats_v2 (1 GB), Standard_B2als_v2 (4 GB) or Standard_B2as_v2 (8 GB)."
  }
}

variable "managed_postgres" {
  description = "Also create Azure Database for PostgreSQL. It costs extra, so K3s runs the database by default."
  type        = bool
  default     = false
}
