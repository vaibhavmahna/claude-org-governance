terraform {
  # The Anthropic provider requires Terraform 1.11 or later.
  required_version = ">= 1.11.0"

  required_providers {
    anthropic = {
      # The only official source. Without it Terraform looks for hashicorp/anthropic.
      source = "anthropics/anthropic"
      # The provider is in public beta: commit .terraform.lock.hcl so every run
      # uses the same release until someone runs `terraform init -upgrade`.
    }
  }

  # State holds the org layout and member emails: keep it in an encrypted,
  # versioned, access-controlled backend with locking. Values come from
  # -backend-config at init time (see .github/actions/terraform-init).
  backend "azurerm" {
    use_oidc         = true
    use_azuread_auth = true
  }
}
