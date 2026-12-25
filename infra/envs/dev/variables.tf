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
