# Claude Org Governance as Code

[![ci](https://github.com/vaibhavmahna/claude-org-governance/actions/workflows/ci.yml/badge.svg)](https://github.com/vaibhavmahna/claude-org-governance/actions/workflows/ci.yml)

Manage who can use Claude, where, and with what permissions, the same way you manage cloud infrastructure: in Git, through pull requests, with policy checks, human approval and drift detection.

Built on Anthropic's official Terraform provider ([`anthropics/anthropic`](https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/terraform), public beta) and Workload Identity Federation, so **no Claude API key exists anywhere** in this setup.

> Lab and portfolio project by [Vaibhav Mahna](https://vaibhavmahna.com). The `access.yaml` in this repo is example data. For a real organization, keep the repo private: it lists people and roles.

## Highlights

- **No API keys:** GitHub Actions authenticates with short-lived tokens
- **Policy as code:** every access rule is unit tested and checked on each PR
- **Human approval:** nothing is applied without review
- **Drift detection:** nightly check for changes made outside Git

## Proven in a live organization

This template runs a real Claude organization from a private copy (`access.yaml` there lists real people). The first full cycle, end to end:

1. A PR changed `access.yaml`; CI ran the policy checks and a keyless `terraform plan` against the live org.
2. After merge, the `apply` job waited for a human approval on the `production` environment.
3. Apply result: `2 imported, 0 added, 0 changed, 0 destroyed`, followed by a clean `No changes` check.
4. The nightly drift job ran clean; no Claude API key or Azure storage key was used at any step.

**Lesson learned:** organization admins are automatically granted `workspace_admin` on every new workspace. Without importing those memberships, the next plan tries to create a membership that already exists. [`docs/bootstrap.md`](docs/bootstrap.md) covers the import.

## What it manages

| Resource | Purpose |
| --- | --- |
| Workspaces | One per team and environment (`platform-dev`, `platform-prod`), deletion protection on by default |
| Workspace members | People and roles from `access.yaml`: joiners, movers and leavers through PRs |
| Service accounts | One machine identity per workload instead of shared API keys |
| Federation issuer and rules | Keyless access: a GitHub Actions run from a named repo and branch gets a short-lived Claude token |

## How a change flows

```mermaid
flowchart LR
    A[Edit access.yaml] --> B[Pull request]
    B --> C[Policy check<br/>scripts/check_access.py]
    C --> D[fmt, validate,<br/>Checkov]
    D --> E[terraform plan<br/>keyless WIF auth]
    E --> F[Review + merge<br/>CODEOWNERS]
    F --> G[Approve 'production'<br/>environment]
    G --> H[terraform apply]
    H --> I[Nightly drift check<br/>opens an issue on drift]
```

## Guardrails

**Access policy** (`scripts/check_access.py`, enforced on every PR):

- Every workspace has an owner, a description, at least one admin, and at most two admins.
- Production workspaces (`*-prod`) have no interactive developers, and their workloads get `workspace:inference` only.
- Service accounts never get admin roles.
- Federated workloads must pin a repository by numeric ID and use `refs/heads/main` or a tag, so feature branches can't act.

**Pipeline:**

- **No API keys:** GitHub Actions exchanges its OIDC token for Claude access, and the job fails if an API key is present.
- **Separate identities:** plan and drift run under one federation rule, apply under another. The apply rule matches only tokens issued for the `production` environment, which requires a human reviewer.
- **One apply at a time:** applies run under a concurrency lock. The saved plan never leaves the runner.
- **State:** kept in Azure Storage with Entra ID auth over OIDC, so no storage keys either.
- **Drift:** a nightly `plan` and `plan -refresh-only` catch changes made by hand in the Console and open an issue.

**AI-assisted authoring:** Claude Code edits this repo using the [Terraform MCP server](https://github.com/hashicorp/terraform-mcp-server) (`.mcp.json`) for current provider docs, under the rules in [`CLAUDE.md`](CLAUDE.md): it never applies, never reads state, never adds secrets.

## Example: a change that gets rejected

A pull request tries to give the production workload developer access:

```diff
   rag-platform-prod:
-    scope: workspace:inference
+    scope: workspace:developer
```

The policy check fails the pull request before Terraform runs:

```console
$ python scripts/check_access.py access.yaml --allow-placeholders
::error file=access.yaml::workspace 'platform-prod' service account 'rag-platform-prod': production workloads get workspace:inference only

1 policy violation(s) in access.yaml
```

## Repository layout

```
access.yaml                 Who has access: workspaces, members, service accounts, GitHub workloads
main.tf                     Reads access.yaml; GitHub federation issuer; one module per workspace
modules/workspace/          Workspace, members, service accounts, federation rules
scripts/check_access.py     Access policy checks
tests/                      Unit tests for every policy rule
.github/workflows/          ci (policy, validate, plan on PRs), apply (approved), drift (nightly)
.github/actions/setup/      Terraform + keyless Claude auth + Azure state backend
.mcp.json, CLAUDE.md        Claude Code + Terraform MCP server setup and rules
docs/                       Bootstrap, runbook, threat model
```

## Getting started

1. Bootstrap the organization once: [`docs/bootstrap.md`](docs/bootstrap.md).
2. Replace the example data in `access.yaml` with real user IDs and GitHub repository IDs.
3. Open a PR and watch the plan, then merge and approve the apply.

Day-to-day operations (joiner, mover, leaver, new workload, drift, break-glass): [`docs/runbook.md`](docs/runbook.md).

## Local development

```bash
pip install -r requirements-dev.txt
python scripts/check_access.py access.yaml --allow-placeholders
pytest -q
terraform fmt -check -recursive
terraform init -backend=false && terraform validate
```

Running a real plan locally needs `ant auth login --profile admin --scope org:admin`, `export ANTHROPIC_PROFILE=admin`, `az login` for the state backend, and `-var-file=example.tfvars` with your organization ID.

## Status

The provider is in beta, so pin it by committing `.terraform.lock.hcl` in your own copy. Some organization features, such as customer-managed keys and compliance settings, may need an enterprise plan; they are on the [roadmap](docs/runbook.md#roadmap), not in the code.
