variable "aws_region" {
  description = "AWS region where the worker functions and quote-state table are created."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project prefix used in AWS resource names."
  type        = string
  default     = "smart-quoter"

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]*$", var.project_name))
    error_message = "project_name must contain only lowercase letters, digits, and hyphens."
  }
}

variable "environment" {
  description = "Deployment environment, such as dev, staging, or prod."
  type        = string
  default     = "dev"

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9-]*$", var.environment))
    error_message = "environment must contain only lowercase letters, digits, and hyphens."
  }
}

variable "artifact_bucket_name" {
  description = "Globally unique name for the S3 bucket that stores Lambda deployment ZIPs."
  type        = string

  validation {
    condition = (
      length(var.artifact_bucket_name) >= 3 &&
      length(var.artifact_bucket_name) <= 63 &&
      can(regex("^[a-z0-9][a-z0-9.-]*[a-z0-9]$", var.artifact_bucket_name)) &&
      !strcontains(var.artifact_bucket_name, "..")
    )
    error_message = "artifact_bucket_name must be a valid 3-63 character lowercase S3 bucket name."
  }
}

variable "lambda_runtime" {
  description = "Python runtime used by all worker functions."
  type        = string
  default     = "python3.11"

  validation {
    condition     = var.lambda_runtime == "python3.11"
    error_message = "The packaging script currently builds artifacts for Python 3.11."
  }
}

variable "lambda_memory_size" {
  description = "Memory in MiB allocated to each worker function."
  type        = number
  default     = 512

  validation {
    condition     = var.lambda_memory_size >= 128 && var.lambda_memory_size <= 10240 && var.lambda_memory_size % 64 == 0
    error_message = "lambda_memory_size must be a multiple of 64 between 128 and 10240 MiB."
  }
}

variable "lambda_timeout" {
  description = "Timeout in seconds for each worker function."
  type        = number
  default     = 120

  validation {
    condition     = var.lambda_timeout >= 1 && var.lambda_timeout <= 900
    error_message = "lambda_timeout must be between 1 and 900 seconds."
  }
}

variable "function_environment" {
  description = "Additional environment variables keyed by worker name. Avoid putting secrets in Terraform state."
  type        = map(map(string))
  default     = {}
  sensitive   = true
}
