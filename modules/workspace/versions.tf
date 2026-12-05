terraform {
  required_providers {
    anthropic = {
      # Every module that uses the provider must name the official source.
      source = "anthropics/anthropic"
    }
  }
}
