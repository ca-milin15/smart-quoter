# Worker Lambda infrastructure

This Terraform configuration deploys the six standalone projects under `backend/functions` as independent AWS Lambda functions. It also creates the shared quote-state DynamoDB table, a private/versioned S3 bucket for deployment packages, and per-function IAM roles. Only the orchestrator receives permission to invoke the five workers and read or write quote state.

The separate `backend/api` Lambda and API Gateway are not included.

## Prerequisites

- Terraform 1.5 or later.
- Python 3.11 and pip.
- AWS credentials configured for the account and region. The deploying identity needs permission to manage Lambda, IAM, DynamoDB, and the artifact bucket.
- A globally unique, unused S3 bucket name for `artifact_bucket_name`.

## Build deployment packages

Run from the repository root. The script installs each worker's own `requirements.txt` and creates a ZIP containing its project, the `backend` package roots, and dependencies built for AWS Lambda Python 3.11 on x86_64.

```powershell
python terraform\package_lambdas.py
```

Artifacts are written to `terraform/dist/`. Build packages again whenever source code or a project's dependencies change. To build a subset:

```powershell
python terraform\package_lambdas.py --function researcher_a --function researcher_orchestrator
```

## Configure and deploy

Run Terraform from `terraform`:

```powershell
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan -var="artifact_bucket_name=your-globally-unique-bucket-name"
terraform apply -var="artifact_bucket_name=your-globally-unique-bucket-name"
```

Set `aws_region`, `project_name`, and `environment` as needed. Lambda functions default to Python 3.11, 512 MiB, and a 120-second timeout. `environment.tf` is the single source for the supported Lambda environment-variable mappings. Terraform generates the orchestrator's five worker names and `QUOTE_STATE_TABLE`; these must not be overridden. The DynamoDB table uses on-demand billing, point-in-time recovery, and a string `quote_id` partition key; deletion protection is enabled when `environment` is `prod`.

Copy `terraform.tfvars.example` to the ignored `terraform.tfvars` and set your values. Run this from the repository root:

```powershell
Copy-Item terraform\terraform.tfvars.example terraform\terraform.tfvars
```

Supply optional application settings in that file:

```hcl
function_environment = {
  researcher_a = {
    DEEPSEEK_API_KEY = "your-deepseek-api-key"
    SERPER_API_KEY   = "your-serper-api-key"
  }
  researcher_b = {
    ANTHROPIC_API_KEY = "your-anthropic-api-key"
    SERPER_API_KEY    = "your-serper-api-key"
  }
  quoter_analyzer = {
    OPENAI_API_KEY = "your-openai-api-key"
  }
}
```

Only the app-supported values are accepted: `researcher_a` reads `DEEPSEEK_API_KEY` and `SERPER_API_KEY`; `researcher_b` reads `ANTHROPIC_API_KEY` and `SERPER_API_KEY`; `quoter_analyzer` reads `OPENAI_API_KEY`; and `report_builder` can read `REPORT_BUCKET`. Provider credentials are optional at deploy time, but the corresponding integrations need valid credentials to run. `REPORT_BUCKET` is currently only a setting: report rendering/storage is a TODO, and this configuration does not grant that function access to a report bucket.

Do not commit credentials, `terraform.tfvars`, Terraform state, or deployment ZIPs. Marking the input sensitive hides values in normal CLI output but Terraform still stores Lambda environment values in state; use an encrypted remote state backend with restricted access.

Terraform manages the S3 bucket and retains package object versions; empty the bucket and remove its versioned objects before destroying the configuration. The bucket has public access blocked and server-side encryption enabled.

## Resources created

- Six Lambda functions, each using its own project handler and dependency set.
- Six execution roles with CloudWatch Logs permissions.
- An orchestrator-only policy for `lambda:InvokeFunction` on the five workers and `dynamodb:GetItem`/`dynamodb:PutItem` on the quote-state table.
- The on-demand DynamoDB quote-state table.
- A private, encrypted, versioned S3 deployment-artifact bucket.
