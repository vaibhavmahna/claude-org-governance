# One Claude workspace with its people, machine identities and keyless federation.
# Deletion protection is on by default in the provider, so a destroy in a bad
# plan stops with an error instead of archiving the workspace and its keys.

resource "anthropic_workspace" "this" {
  name = var.name
}

# People. Keyed by user ID so a renamed person or a changed email does not
# recreate the membership.
resource "anthropic_workspace_member" "this" {
  for_each = { for m in var.members : m.user_id => m }

  workspace_id   = anthropic_workspace.this.id
  user_id        = each.value.user_id
  workspace_role = each.value.role
}

# Machine identities: one service account per workload instead of shared API keys.
resource "anthropic_service_account" "this" {
  for_each = var.service_accounts

  name        = "${var.name}-${each.key}"
  description = each.value.description

  # A rename replaces the account, and the API won't archive the old one while a
  # federation rule still targets it, so create the new one first.
  lifecycle {
    create_before_destroy = true
  }
}

resource "anthropic_workspace_service_account" "this" {
  for_each = var.service_accounts

  workspace_id       = anthropic_workspace.this.id
  service_account_id = anthropic_service_account.this[each.key].id
  workspace_role     = each.value.role
}

# Keyless access: a GitHub Actions run from the named repository and branch
# exchanges its OIDC token for a short-lived token that acts as the service
# account in this workspace. The rule matches claims rather than the subject,
# because GitHub writes the subject in more than one format.
resource "anthropic_federation_rule" "github" {
  for_each = { for k, sa in var.service_accounts : k => sa if sa.github != null }

  name      = "${var.name}-${each.key}"
  issuer_id = var.github_issuer_id

  match = {
    claims = {
      repository_id       = tostring(each.value.github.repository_id)
      repository_owner_id = tostring(each.value.github.repository_owner_id)
      ref                 = each.value.github.ref
      event_name          = "push"
    }
  }

  # Through the API a rule can only grant workspace:developer or workspace:inference.
  oauth_scope = each.value.github.scope
  target = {
    service_account = { service_account_id = anthropic_service_account.this[each.key].id }
  }
  workspace_id = anthropic_workspace.this.id

  lifecycle {
    precondition {
      condition     = var.github_issuer_id != null
      error_message = "A GitHub federation issuer is required for service accounts with a github block."
    }
  }
}
