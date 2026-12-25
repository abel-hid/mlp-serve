data "azurerm_subscription" "current" {}

locals {
  # An early warning, then the limit, then a forecast that the limit will be passed.
  budget_alerts = {
    half     = { threshold = 50, type = "Actual" }
    limit    = { threshold = 100, type = "Actual" }
    forecast = { threshold = 100, type = "Forecasted" }
  }
}

# A budget only sends emails. It doesn't stop anything from running.
resource "azurerm_consumption_budget_subscription" "monthly" {
  name            = "mlp-serve-monthly"
  subscription_id = data.azurerm_subscription.current.id
  amount          = var.monthly_budget
  time_grain      = "Monthly"

  time_period {
    start_date = var.budget_start
  }

  dynamic "notification" {
    for_each = local.budget_alerts

    content {
      operator       = "GreaterThanOrEqualTo"
      threshold      = notification.value.threshold
      threshold_type = notification.value.type
      # Emails the subscription's owners, so no address is stored in Git.
      contact_roles = ["Owner"]
    }
  }
}
