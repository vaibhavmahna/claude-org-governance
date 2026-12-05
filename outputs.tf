output "workspaces" {
  description = "Workspace name -> workspace ID"
  value       = { for name, ws in module.workspace : name => ws.workspace_id }
}

output "service_accounts" {
  description = "workspace/service-account -> service account ID (svac_...)"
  value = merge([
    for name, ws in module.workspace : { for sa, id in ws.service_account_ids : "${name}/${sa}" => id }
  ]...)
}

output "federation_rules" {
  description = "workspace/service-account -> federation rule ID (fdrl_...) that its GitHub workflow authenticates with"
  value = merge([
    for name, ws in module.workspace : { for sa, id in ws.federation_rule_ids : "${name}/${sa}" => id }
  ]...)
}

output "github_issuer_id" {
  description = "Federation issuer used for GitHub Actions workloads"
  value       = local.github_issuer_id
}
