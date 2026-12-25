variable "monthly_budget" {
  description = "Monthly spend that triggers the alerts, in the subscription's billing currency."
  type        = number
  default     = 10

  validation {
    condition     = var.monthly_budget > 0 && var.monthly_budget <= 50
    error_message = "Keep the monthly budget between 1 and 50."
  }
}

variable "budget_start" {
  description = "First day of the month the budget starts in. Azure rejects any other day."
  type        = string
  default     = "2026-12-01T00:00:00Z"

  validation {
    condition     = can(regex("^\\d{4}-\\d{2}-01T00:00:00Z$", var.budget_start))
    error_message = "Use the first day of a month, such as 2026-12-01T00:00:00Z."
  }
}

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

variable "github_subject" {
  description = "Start of the subject in this repository's GitHub tokens. The numbers are the account and repository IDs, so a deleted and recreated name can't take over the access."
  type        = string
  default     = "repo:abel-hid@116905215/mlp-serve@1511231529"
}
