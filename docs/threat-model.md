# Threat model

| Threat | Control | Residual risk |
| --- | --- | --- |
| Leaked long-lived API key | No API keys: CI uses Workload Identity Federation; the job fails if a key is present | Console users can still create keys by hand; drift checks don't cover keys |
| Feature branch or fork acts as a workload | Rules match numeric repository and owner IDs, `refs/heads/main` or tags, and `push` events; GitHub doesn't issue OIDC tokens to forks | A compromised `main` branch is trusted |
| Unreviewed access change | CODEOWNERS on `access.yaml`, `.tf` and `.github/`; branch protection; `production` environment approval | Admins can bypass branch protection |
| Plan identity used to apply | Apply rule matches only `environment: production` tokens, which need a reviewer | The plan rule is also org-admin, since no read-only org scope exists |
| Over-privileged access | Policy: at most 2 admins, no admin service accounts, inference-only production workloads | Policy covers `access.yaml`, not manual Console changes (drift check does) |
| Manual changes in the Console | Nightly plan and refresh-only plan open a drift issue | Up to 24 hours before detection |
| Accidental deletion | Provider deletion protection on by default; policy requires an owner and an admin per workspace | Someone can turn deletion protection off in code; review catches it |
| State exposure | Azure Storage with Entra auth over OIDC, no shared keys, versioning; plans never uploaded | Member emails are in state by design |
| Provider schema change (beta) | Lock file committed; upgrades are deliberate PRs; validate in CI | A breaking change needs code updates |
| AI assistant over-reach | `CLAUDE.md`: Claude never applies, never reads state or secrets, never weakens policy | Rules guide an assistant; enforcement is still the pipeline |
