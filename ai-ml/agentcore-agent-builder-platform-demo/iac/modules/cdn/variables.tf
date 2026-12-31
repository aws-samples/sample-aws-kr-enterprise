variable "prefix" {
  type        = string
  description = "Resource name prefix"
}

variable "domain_name" {
  type        = string
  description = "Root domain name (e.g. my-awesome-app.xyz)"
}

variable "alb_dns" {
  type        = string
  description = "ALB DNS name (origin for platform distribution)"
}

variable "alb_arn" {
  type        = string
  description = "Internal ALB ARN for VPC Origin"
}

variable "reports_bucket_regional_domain" {
  type        = string
  description = "S3 reports bucket regional domain name"
}

variable "reports_bucket_id" {
  type        = string
  description = "S3 reports bucket ID for bucket policy"
}

variable "reports_bucket_arn" {
  type        = string
  description = "S3 reports bucket ARN for bucket policy"
}

variable "acm_cert_arn_cloudfront" {
  type        = string
  description = "ACM certificate ARN in us-east-1 for CloudFront"
}

variable "route53_zone_id" {
  type        = string
  description = "Route53 hosted zone ID"
}

variable "vpc_id" {
  type        = string
  description = "VPC ID for CloudFront VPC Origin managed SG lookup"
}

variable "alb_security_group_id" {
  type        = string
  description = "ALB Security Group ID to attach VPC Origin ingress rule"
}

variable "account_id" {
  type        = string
  description = "AWS Account ID for globally unique log bucket naming"
}

variable "aws_region" {
  type        = string
  description = "AWS region for log bucket naming"
}

variable "allowed_source_ips" {
  type        = list(string)
  description = "IPv4 CIDRs allowed to reach the CloudFront distributions"
}

variable "eventbridge_secret" {
  type        = string
  description = "x-api-source value EventBridge presents on POST /api/events/alarm"
  sensitive   = true
}

variable "tags" {
  type        = map(string)
  description = "Common tags"
  default     = {}
}
