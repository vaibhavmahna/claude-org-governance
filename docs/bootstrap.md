# Bootstrap (one time)

Terraform needs an identity that can manage the organization before it can manage anything. Through the API, a federation rule can only grant `workspace:developer` or `workspace:inference`, so the two **organization-admin** rules the pipeline uses are created once by hand in the Claude Console. Everything after that is code.

## 1. Claude organization

1. Sign in to the [Claude Console](https://platform.claude.com) as an organization admin.
2. Note the **organization ID** (Settings, Organization).

## 2. Terraform service account and federation rules (Console)

In **Settings → Workload identity**, use **Connect workload** and choose **GitHub Actions**. The wizard registers GitHub's issuer (`https://token.actions.githubusercontent.com`) if it isn't there yet.

Create one service account, `terraform-governance`, with organization admin rights. Then create two rules that target it, both matching this repository's numeric `repository_id` and `repository_owner_id`:

| Rule | Extra claim to match | Scope | Used by |
| --- | --- | --- | --- |
| `governance-plan` | `environment` = `terraform-plan` | `org:admin` | ci and drift workflows |
| `governance-apply` | `environment` = `production` | `org:admin` | apply workflow |

Get the numeric IDs with `gh api repos/OWNER/REPO --jq .id` and `gh api users/OWNER --jq .id`.

Note the IDs of the service account (`svac_...`), both rules (`fdrl_...`) and the GitHub issuer. Pass the issuer ID to Terraform as `existing_github_issuer_id`, so Terraform doesn't try to create a second GitHub issuer.

> **Why two rules:** both can manage the org, because there is no read-only org scope for planning. Splitting them means a token is only good for apply when GitHub issued it to a job in the `production` environment, which requires a reviewer. The plan job runs only for PRs from this repository (GitHub doesn't issue OIDC tokens to forks), and CODEOWNERS covers `.github/`, so a PR can't quietly change what the plan job runs.

## 3. Terraform state (Azure)

```bash
az group create -n rg-tfstate -l canadacentral
az storage account create -n <unique name> -g rg-tfstate --sku Standard_GRS \
  --min-tls-version TLS1_2 --allow-blob-public-access false --allow-shared-key-access false
az storage container create -n tfstate --account-name <unique name> --auth-mode login
```

- Turn on blob versioning and soft delete for the storage account.
- Create an Entra app registration with **federated credentials** for this repository's `terraform-plan` and `production` environments.
- Grant it **Storage Blob Data Contributor** on the container only.

## 4. GitHub repository settings

**Environments:**

- `terraform-plan`: no reviewers needed.
- `production`: required reviewers (you), and deployment limited to the `main` branch.

**Variables** (Settings → Secrets and variables → Actions → Variables; none of these are secrets):

| Variable | Value |
| --- | --- |
| `CLAUDE_ORGANIZATION_ID` | Organization UUID |
| `CLAUDE_TERRAFORM_SERVICE_ACCOUNT_ID` | `svac_...` |
| `CLAUDE_PLAN_RULE_ID` | `fdrl_...` (governance-plan) |
| `CLAUDE_APPLY_RULE_ID` | `fdrl_...` (governance-apply) |
| `CLAUDE_GITHUB_ISSUER_ID` | `fdis_...` (optional; set if the Console wizard already created the GitHub issuer) |
| `ARM_CLIENT_ID`, `ARM_TENANT_ID`, `ARM_SUBSCRIPTION_ID` | Entra app and subscription |
| `TFSTATE_RESOURCE_GROUP`, `TFSTATE_STORAGE_ACCOUNT`, `TFSTATE_CONTAINER` | State location |

**Branch protection on `main`:** require PRs, CODEOWNERS review, and the `Policy, tests and static checks` check (plus `Plan against the live organization` once `CLAUDE_ORGANIZATION_ID` is set).

## 5. First run

1. Set `CLAUDE_GITHUB_ISSUER_ID` in repository variables (and `existing_github_issuer_id` in a local `terraform.tfvars` kept out of git) if the Console wizard already created the GitHub issuer.
2. Import anything that already exists instead of recreating it, for example a workspace:

   ```hcl
   import {
     to = module.workspace["platform-dev"].anthropic_workspace.this
     id = "wrkspc_..."
   }
   ```

3. Organization admins are automatically made `workspace_admin` on every new workspace. After the first apply creates a workspace, import those memberships so the next plan doesn't try to create them again:

   ```hcl
   import {
     to = module.workspace["platform-dev"].anthropic_workspace_member.this["user_..."]
     id = "wrkspc_.../user_..."
   }
   ```

   Delete the import blocks once they have been applied.
4. Open a PR with real data in `access.yaml`, review the plan, merge, approve the apply.
5. Commit the `.terraform.lock.hcl` that `terraform init` creates.
