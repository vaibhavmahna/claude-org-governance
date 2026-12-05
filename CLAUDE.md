# Working in this repo (instructions for Claude Code)

This repo governs a live Claude organization. Treat every change as a production access change.

## Rules

- Never run `terraform apply` or `terraform destroy`. Applies happen only in the `apply` workflow after a human approves the `production` environment.
- Never read or print `*.tfstate`, `*.tfplan`, `*.tfvars` (except `example.tfvars`) or anything under `.terraform/`.
- Never add an API key, token or secret to any file. CI authenticates with Workload Identity Federation; locally the user runs `ant auth login`.
- Access changes go in `access.yaml`, not in `.tf` files. Terraform code changes only when the model of access changes.
- Never lower a guardrail in `scripts/check_access.py` to make a change pass. Explain the violation instead.

## Before proposing any change

1. Look up current provider documentation through the Terraform MCP server (`.mcp.json`) for the `anthropics/anthropic` provider. The provider is in beta and its arguments can change.
2. Edit `access.yaml` or the Terraform.
3. Run, in order:
   - `python scripts/check_access.py access.yaml`
   - `pytest -q`
   - `terraform fmt -recursive`
   - `terraform validate`
4. If the user has authenticated, run `terraform plan` and summarize it: what is added, changed and destroyed, and anything that removes access.

## Common requests

- **Joiner:** add a member under the right workspace with the least role that works (usually `workspace_user` or `workspace_developer`).
- **Mover:** change the role or move the entry between workspaces in one PR.
- **Leaver:** remove the member entry from every workspace in one PR.
- **New workload:** add a service account with a `github` block; production workspaces get `workspace:inference` only.
