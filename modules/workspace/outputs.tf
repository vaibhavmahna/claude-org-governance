output "workspace_id" {
  value = anthropic_workspace.this.id
}

output "service_account_ids" {
  value = { for k, sa in anthropic_service_account.this : k => sa.id }
}

output "federation_rule_ids" {
  value = { for k, r in anthropic_federation_rule.github : k => r.id }
}
