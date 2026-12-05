locals {
  access     = yamldecode(file("${path.module}/${var.access_file}"))
  workspaces = local.access.workspaces

  # A GitHub issuer is needed only if some service account declares a GitHub workload.
  github_workloads = flatten([
    for ws, cfg in local.workspaces : [
      for name, sa in try(cfg.service_accounts, {}) : "${ws}/${name}" if try(sa.github, null) != null
    ]
  ])
  create_github_issuer = length(local.github_workloads) > 0 && var.existing_github_issuer_id == null

  github_issuer_id = (
    var.existing_github_issuer_id != null
    ? var.existing_github_issuer_id
    : one(anthropic_federation_issuer.github[*].id)
  )
}

# GitHub's OIDC issuer; its signing keys come from OIDC discovery. Shared by every
# workspace, so it lives at the root rather than in the workspace module.
resource "anthropic_federation_issuer" "github" {
  count = local.create_github_issuer ? 1 : 0

  name       = "github-actions"
  issuer_url = "https://token.actions.githubusercontent.com"
}

module "workspace" {
  source   = "./modules/workspace"
  for_each = local.workspaces

  name             = each.key
  members          = try(each.value.members, [])
  service_accounts = try(each.value.service_accounts, {})
  github_issuer_id = local.github_issuer_id
}
