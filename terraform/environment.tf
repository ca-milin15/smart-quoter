variable "function_environment" {
  description = "Optional application environment variables keyed by worker name. Values are stored in Terraform state."
  type        = map(map(string))
  default     = {}
  sensitive   = true

  validation {
    condition = alltrue([
      for function_name, environment_variables in var.function_environment :
      contains(
        [
          "researcher_orchestrator",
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
            function_name == "researcher_a" ? ["DEEPSEEK_API_KEY", "SERPER_API_KEY"] :
            function_name == "researcher_b" ? ["ANTHROPIC_API_KEY", "SERPER_API_KEY"] :
            function_name == "quoter_analyzer" ? ["OPENAI_API_KEY"] :
            function_name == "report_builder" ? ["REPORT_BUCKET"] :
            [],
            variable_name
          )
      ])
    ])
    error_message = "Use only supported application environment variables for their corresponding worker; orchestrator variables are managed by Terraform."
  }
}

locals {
  required_function_environment = {
    researcher_orchestrator = {
      QUOTE_STATE_TABLE             = aws_dynamodb_table.quote_state.name
      RESEARCHER_A_FUNCTION_NAME    = local.function_names.researcher_a
      RESEARCHER_B_FUNCTION_NAME    = local.function_names.researcher_b
      QUOTER_ANALYZER_FUNCTION_NAME = local.function_names.quoter_analyzer
      QUOTER_HOST_FUNCTION_NAME     = local.function_names.quoter_host
      REPORT_BUILDER_FUNCTION_NAME  = local.function_names.report_builder
    }
    researcher_a    = {}
    researcher_b    = {}
    quoter_analyzer = {}
    quoter_host     = {}
    report_builder  = {}
  }

  lambda_environment = {
    for function_name in keys(local.functions) :
    function_name => merge(
      lookup(var.function_environment, function_name, {}),
      local.required_function_environment[function_name]
    )
  }
}
