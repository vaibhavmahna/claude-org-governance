variable "name" {
  description = "Workspace name (lowercase letters, digits and hyphens)"
  type        = string
}

variable "members" {
  description = "People in the workspace and their roles"
  type = list(object({
    name    = string
    email   = string
    user_id = string
    role    = string
  }))
  default = []
}

variable "service_accounts" {
  description = "Machine identities in the workspace, optionally federated to a GitHub repository"
  type = map(object({
    description = string
    role        = string
    github = optional(object({
      repository          = string
      repository_id       = number
      repository_owner_id = number
      ref                 = string
      scope               = string
    }))
  }))
  default = {}
}

variable "github_issuer_id" {
  description = "Federation issuer for GitHub Actions; required when any service account has a github block"
  type        = string
  default     = null
}
