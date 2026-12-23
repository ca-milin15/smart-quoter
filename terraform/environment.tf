variable "function_environment" {
  description = "Optional application environment variables keyed by API or worker project. Values are stored in Terraform state."
  type        = map(map(string))
  default     = {}
  sensitive   = true

  validation {
    condition = alltrue([
      for function_name, environment_variables in var.function_environment :
      contains(
        [
          "researcher_orchestrator",
          "api",
          "researcher_a",
          "researcher_b",
          "quoter_analyzer",
          "quoter_host",
          "report_builder",
        ],
        function_name
        ) && alltrue([
          for variable_name in keys(environment_variables) :
          contains(
            function_name == "researcher_orchestrator" ? ["HF_TOKEN", "HF_MODEL"] :
            function_name == "researcher_a" ? ["HF_TOKEN", "HF_MODEL", "QUOTER_ANALYZER_FUNCTION_NAME", "DEEPSEEK_API_KEY", "SERPER_API_KEY"] :
            function_name == "researcher_b" ? ["HF_TOKEN", "HF_MODEL", "QUOTER_ANALYZER_FUNCTION_NAME", "ANTHROPIC_API_KEY", "SERPER_API_KEY"] :
            function_name == "quoter_analyzer" ? ["HF_TOKEN", "HF_MODEL", "OPENAI_API_KEY"] :
            function_name == "quoter_host" ? ["HF_TOKEN", "HF_MODEL", "QUOTER_ANALYZER_FUNCTION_NAME"] :
            function_name == "report_builder" ? ["HF_TOKEN", "HF_MODEL"] :
            [],
            variable_name
          )
      ])
    ])
    error_message = "Use only supported application environment variables for their corresponding worker; Terraform-owned variables are managed by Terraform."
  }
}

locals {
  required_function_environment = {
    api = {
      RESEARCHER_ORCHESTRATOR_FUNCTION_NAME = local.function_names.researcher_orchestrator
    }
    researcher_orchestrator = {
      RESEARCHER_A_FUNCTION_NAME    = local.function_names.researcher_a
      RESEARCHER_B_FUNCTION_NAME    = local.function_names.researcher_b
      QUOTER_ANALYZER_FUNCTION_NAME = local.function_names.quoter_analyzer
      QUOTER_HOST_FUNCTION_NAME     = local.function_names.quoter_host
      POSTGRES_HOST                 = aws_db_instance.postgres.address
      POSTGRES_PORT                 = tostring(aws_db_instance.postgres.port)
      POSTGRES_DB                   = var.postgres_database_name
      POSTGRES_SECRET_ARN           = aws_db_instance.postgres.master_user_secret[0].secret_arn
    }
    researcher_a = {
      QUOTER_ANALYZER_FUNCTION_NAME = local.function_names.quoter_analyzer
    }
    researcher_b = {
      QUOTER_ANALYZER_FUNCTION_NAME = local.function_names.quoter_analyzer
    }
    quoter_analyzer = {
      QUOTER_HOST_FUNCTION_NAME = local.function_names.quoter_host
    }
    quoter_host = {
      QUOTER_ANALYZER_FUNCTION_NAME = local.function_names.quoter_analyzer
      REPORT_BUILDER_FUNCTION_NAME  = local.function_names.report_builder
    }
    report_builder = {
      REPORT_BUCKET = aws_s3_bucket.report_storage.id
    }
  }

  lambda_environment = {
    for function_name in keys(local.functions) :
    function_name => merge(
      lookup(var.function_environment, function_name, {}),
      local.required_function_environment[function_name]
    )
  }
}
