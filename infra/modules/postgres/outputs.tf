output "database_url" {
  description = "Connection string for the API."
  value       = "postgresql+psycopg://${azurerm_postgresql_flexible_server.this.administrator_login}:${random_password.admin.result}@${azurerm_postgresql_flexible_server.this.fqdn}:5432/${azurerm_postgresql_flexible_server_database.mlp.name}?sslmode=require"
  sensitive   = true
}
