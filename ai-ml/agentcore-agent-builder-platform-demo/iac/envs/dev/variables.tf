variable "aws_region" {
  type        = string
  default     = "ap-northeast-2"
  description = "AWS region for deployment"
}

variable "project" {
  type        = string
  default     = "aiops-v2"
  description = "Project name prefix"
}

variable "env" {
  type        = string
  default     = "dev"
  description = "Environment (dev/staging/prod)"
}

variable "vpc_cidr" {
  type        = string
  default     = "10.1.0.0/16"
  description = "VPC CIDR block"
}

variable "domain_name" {
  type        = string
  default     = ""
  description = "Route53 hosted zone domain name (optional — if empty, uses CloudFront default domain)"
}

variable "alb_deletion_protection" {
  type        = bool
  default     = false
  description = "ALB deletion protection. Defaults to false for this demo env so `terraform destroy` can tear down the ALB; set true for prod."
}

################################################################################
# >>> Fill out your source IP <<<
#
# CloudFront only accepts requests from these IPv4 CIDRs. Replace the placeholder
# with the PUBLIC IP you browse from, e.g. ["203.0.113.10/32"].
# Find it with: curl -s https://checkip.amazonaws.com
#
# terraform plan/apply (and deploy-all.sh) FAILS until this is replaced.
# To keep your IP out of version control, set it in the environment instead:
#   export TF_VAR_allowed_source_ips='["203.0.113.10/32"]'
################################################################################
variable "allowed_source_ips" {
  type        = list(string)
  default     = ["FILL_OUT_YOUR_SOURCE_IP/32"]
  description = "IPv4 CIDRs allowed to reach CloudFront (platform UI/API and reports)"

  validation {
    condition = length(var.allowed_source_ips) > 0 && alltrue([
      for cidr in var.allowed_source_ips :
      can(cidrnetmask(cidr)) && try(tonumber(split("/", cidr)[1]) >= 8, false)
    ])
    error_message = "Fill out your source IP: set allowed_source_ips in iac/envs/dev/variables.tf (or TF_VAR_allowed_source_ips) to your public IPv4 CIDR, e.g. [\"203.0.113.10/32\"]. Prefixes wider than /8 are rejected."
  }
}
