################################################################################
# WAF — source IP allowlist for both CloudFront distributions
#
# Default action is BLOCK. Only the CIDRs in var.allowed_source_ips reach the
# platform and the reports distribution. This is a network-level gate in front
# of the application's own authentication, not a replacement for it.
#
# Web ACLs with scope CLOUDFRONT must be created in us-east-1.
################################################################################

resource "aws_wafv2_ip_set" "allowed_sources" {
  provider           = aws.us_east_1
  name               = "${var.prefix}-allowed-sources"
  description        = "Source IPv4 CIDRs allowed to reach CloudFront"
  scope              = "CLOUDFRONT"
  ip_address_version = "IPV4"
  # Normalize to the network address (e.g. 203.0.113.7/24 -> 203.0.113.0/24).
  addresses = distinct([for cidr in var.allowed_source_ips : cidrsubnet(cidr, 0, 0)])
  tags      = var.tags
}

resource "aws_wafv2_web_acl" "cloudfront" {
  provider    = aws.us_east_1
  name        = "${var.prefix}-cloudfront-allowlist"
  description = "Block all viewers except the allowed source IPs"
  scope       = "CLOUDFRONT"

  default_action {
    block {}
  }

  rule {
    name     = "allow-source-ips"
    priority = 0

    action {
      allow {}
    }

    statement {
      ip_set_reference_statement {
        arn = aws_wafv2_ip_set.allowed_sources.arn
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.prefix}-allow-source-ips"
      sampled_requests_enabled   = true
    }
  }

  # EventBridge delivers CloudWatch alarms to the platform through CloudFront
  # and has no fixed source IP. Let through only that one path, and only with
  # the deploy-time secret the API itself verifies (see routers/events.py).
  rule {
    name     = "allow-eventbridge-alarm"
    priority = 1

    action {
      allow {}
    }

    statement {
      and_statement {
        statement {
          byte_match_statement {
            search_string         = "/api/events/alarm"
            positional_constraint = "EXACTLY"
            field_to_match {
              uri_path {}
            }
            text_transformation {
              priority = 0
              type     = "NONE"
            }
          }
        }
        statement {
          byte_match_statement {
            search_string         = var.eventbridge_secret
            positional_constraint = "EXACTLY"
            field_to_match {
              single_header {
                name = "x-api-source"
              }
            }
            text_transformation {
              priority = 0
              type     = "NONE"
            }
          }
        }
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "${var.prefix}-allow-eventbridge-alarm"
      # Sampled requests expose header values, which would include the secret.
      sampled_requests_enabled = false
    }
  }

  visibility_config {
    cloudwatch_metrics_enabled = true
    metric_name                = "${var.prefix}-cloudfront-allowlist"
    sampled_requests_enabled   = true
  }

  tags = var.tags
}
