variable "organization_id" {
  description = "Claude organization ID (UUID), from Console -> Settings -> Organization"
  type        = string

  validation {
    condition     = can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.organization_id))
    error_message = "organization_id must be the organization's UUID."
  }
}

variable "existing_github_issuer_id" {
  description = <<-EOT
    ID of a GitHub Actions federation issuer that already exists (for example the one
    the Console wizard created during bootstrap). Leave null to let Terraform create one.
  EOT
  type        = string
  default     = null
}

variable "access_file" {
  description = "Path to the access definition, relative to this module"
  type        = string
  default     = "access.yaml"
}
