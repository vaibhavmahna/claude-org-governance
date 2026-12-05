# Runbook

Every change is a PR to `access.yaml`. The PR shows the policy result and the plan; merging and approving `production` applies it.

## Joiner

1. Find the person's user ID (Console, Settings → Members). They must have accepted the organization invite first.
2. Add them under each workspace they need, with the least role that works:

   ```yaml
   - name: Priya Shah
     email: priya@example.com
     user_id: user_01...
     role: workspace_developer
   ```

3. Open a PR. Check that the plan shows only `anthropic_workspace_member` additions.

## Mover

Change `role`, or move the entry to another workspace, in one PR. The plan shows an update in place for a role change, or a remove plus an add for a workspace move.

## Leaver

Remove the person's entries from **every** workspace in one PR, and merge it on their last day. Removing them from the organization itself stays a Console action.

## New workload (keyless)

1. Add a service account with a `github` block under the workspace.
2. After apply, copy the `federation_rules` and `service_accounts` outputs into the workload repository's variables.
3. In that repository's workflow, request an OIDC token with audience `https://api.anthropic.com` and set the federation environment variables. The Claude SDK exchanges the token itself.

Production workspaces get `scope: workspace:inference` and a role of `workspace_user`.

## Drift issue opened

Someone changed the organization in the Console. Look at the plan in the issue, then either:

- **Revert:** re-run the `apply` workflow, which puts the organization back to match the code, or
- **Adopt:** update `access.yaml` in a PR so the code matches the intended state.

Close the issue when the next drift run is clean.

## Break-glass

If the pipeline is broken and access must change now (for example, an urgent leaver):

1. Make the change in the Console as an org admin.
2. Open a PR the same day that makes `access.yaml` match.
3. Expect a drift issue until it merges; link it in the PR.

## Rotating and auditing

- There are no API keys to rotate. Review the federation rules each quarter: each should still match exactly one repository, branch and environment.
- Workspace and member changes are visible in Git history (who proposed them) and in GitHub environment approvals (who approved them).

## Roadmap

- Usage telemetry destination (OpenTelemetry) per workspace
- Workspace rate-limit reporting from the provider's data sources
- Customer-managed encryption keys and compliance settings, where the plan allows
- Policy as OPA/Conftest on the plan JSON, in addition to the YAML checks
- Entra ID group sync: generate members from an Entra group instead of listing people
