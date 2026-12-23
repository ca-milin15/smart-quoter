variable "aws_region" {
  description = "AWS region where the Smart Quoter resources are created."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Project prefix used in AWS resource names."
  type        = string
  default     = "smart-quoter"

  validation {
    condition     = length(var.project_name) <= 16 && can(regex("^[a-z0-9][a-z0-9-]*$", var.project_name))
    error_message = "project_name must be at most 16 characters and contain only lowercase letters, digits, and hyphens."
  }
}

variable "environment" {
  description = "Deployment environment, such as dev, staging, or prod."
  type        = string
  default     = "dev"

  validation {
    condition     = length(var.environment) <= 10 && can(regex("^[a-z0-9][a-z0-9-]*$", var.environment))
    error_message = "environment must be at most 10 characters and contain only lowercase letters, digits, and hyphens."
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
  description = "Python runtime used by the API and worker Lambda functions."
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

variable "api_allowed_origins" {
  description = "Browser origins allowed by API Gateway CORS. Add the deployed frontend origin before connecting it."
  type        = list(string)
  default     = ["http://localhost:3000"]

  validation {
    condition     = length(var.api_allowed_origins) > 0 && alltrue([for origin in var.api_allowed_origins : can(regex("^https?://[^/]+$", origin))])
    error_message = "api_allowed_origins must contain one or more HTTP or HTTPS origins."
  }
}

variable "vpc_cidr" {
  description = "CIDR block for the private application VPC."
  type        = string
  default     = "10.0.0.0/16"
}

variable "postgres_engine_version" {
  description = "Optional PostgreSQL engine version supported in the selected region; leave null to use the AWS default."
  type        = string
  default     = null
  nullable    = true
}

variable "postgres_instance_class" {
  description = "RDS PostgreSQL instance class."
  type        = string
  default     = "db.t4g.micro"
}

variable "postgres_allocated_storage" {
  description = "Initial encrypted PostgreSQL storage in GiB."
  type        = number
  default     = 20

  validation {
    condition     = var.postgres_allocated_storage >= 20 && var.postgres_allocated_storage <= 65536
    error_message = "postgres_allocated_storage must be between 20 and 65536 GiB."
  }
}

variable "postgres_max_allocated_storage" {
  description = "Maximum autoscaled PostgreSQL storage in GiB."
  type        = number
  default     = 100

  validation {
    condition     = var.postgres_max_allocated_storage >= var.postgres_allocated_storage && var.postgres_max_allocated_storage <= 65536
    error_message = "postgres_max_allocated_storage must be at least postgres_allocated_storage and no more than 65536 GiB."
  }
}

variable "postgres_database_name" {
  description = "Initial PostgreSQL database name."
  type        = string
  default     = "smartquoter"

  validation {
    condition     = can(regex("^[A-Za-z][A-Za-z0-9_]{0,62}$", var.postgres_database_name))
    error_message = "postgres_database_name must be 1-63 letters, digits, or underscores and start with a letter."
  }
}

variable "postgres_master_username" {
  description = "PostgreSQL master username. RDS stores the generated password in Secrets Manager."
  type        = string
  default     = "smartquoter_admin"

  validation {
    condition     = can(regex("^[A-Za-z][A-Za-z0-9_]{0,62}$", var.postgres_master_username))
    error_message = "postgres_master_username must be 1-63 letters, digits, or underscores and start with a letter."
  }
}

variable "postgres_port" {
  description = "PostgreSQL listener port."
  type        = number
  default     = 5432

  validation {
    condition     = var.postgres_port >= 1 && var.postgres_port <= 65535
    error_message = "postgres_port must be between 1 and 65535."
  }
}

variable "postgres_backup_retention_days" {
  description = "Number of days to retain automated PostgreSQL backups."
  type        = number
  default     = 7

  validation {
    condition     = var.postgres_backup_retention_days >= 1 && var.postgres_backup_retention_days <= 35
    error_message = "postgres_backup_retention_days must be between 1 and 35."
  }
}

variable "postgres_multi_az" {
  description = "Whether to use a Multi-AZ PostgreSQL deployment. This increases cost."
  type        = bool
  default     = false
}

variable "vector_bucket_name" {
  description = "Optional globally unique S3 bucket name for future embedding data; leave empty to derive a name from account and region."
  type        = string
  default     = ""

  validation {
    condition = (
      var.vector_bucket_name == "" ||
      (
        length(var.vector_bucket_name) >= 3 &&
        length(var.vector_bucket_name) <= 63 &&
        can(regex("^[a-z0-9][a-z0-9.-]*[a-z0-9]$", var.vector_bucket_name)) &&
        !strcontains(var.vector_bucket_name, "..")
      )
    )
    error_message = "vector_bucket_name must be empty or a valid 3-63 character lowercase S3 bucket name."
  }
}

variable "report_bucket_name" {
  description = "Optional globally unique S3 bucket name for generated quote reports; leave empty to derive a name from account and region."
  type        = string
  default     = ""

  validation {
    condition = (
      var.report_bucket_name == "" ||
      (
        length(var.report_bucket_name) >= 3 &&
        length(var.report_bucket_name) <= 63 &&
        can(regex("^[a-z0-9][a-z0-9.-]*[a-z0-9]$", var.report_bucket_name)) &&
        !strcontains(var.report_bucket_name, "..")
      )
    )
    error_message = "report_bucket_name must be empty or a valid 3-63 character lowercase S3 bucket name."
  }
}
