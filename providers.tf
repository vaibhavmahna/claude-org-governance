# Credentials come from the environment, never from this file:
#   CI    -> a Workload Identity Federation profile (ANTHROPIC_PROFILE) built from
#            the job's GitHub OIDC token, so no API key exists anywhere
#   local -> an `ant auth login --profile admin --scope org:admin` profile
#
# organization_id pins the configuration to one organization: every plan checks
# that the credentials belong to it and refuses to continue otherwise.
provider "anthropic" {
  organization_id = var.organization_id
}
