# AWS deployment

This Terraform configuration deploys the Smart Quoter API and six worker Lambdas, plus their AWS dependencies. It provisions an API Gateway HTTP API, a private PostgreSQL database for quote state, the VPC networking required by the orchestrator, the existing Lambda artifact bucket, and a private S3 bucket reserved for future embeddings.

Provider research and proposal analysis currently use model-generated text rather than live vendor searches or price verification. The report builder renders the approved proposal to PDF and stores it in a private S3 report bucket.

The embeddings bucket is only storage infrastructure; the application does not yet index or query embeddings. The Next.js frontend is not deployed by Terraform and currently has no API URL setting or API calls. After frontend integration, use the `api_base_url` Terraform output as its API endpoint and add the deployed frontend origin to `api_allowed_origins`.

The API Gateway endpoint is public and does not have authentication configured. Add an authorizer or another access-control layer before exposing sensitive workflows to untrusted users. HTTP API integrations have a 30-second request limit, even though worker Lambdas can run longer.

## Resources and data behavior

- Seven Lambda functions: the API and six worker projects. The Python project and artifact remain `researcher_orchestrator`, while its deployed AWS Lambda/IAM role name is aligned to `orchestrator`. The API invokes the orchestrator; the orchestrator invokes the five workflow workers; both researchers and the host can invoke the analyzer, the analyzer invokes the host, and the host invokes the report builder after approval.
- API Gateway HTTP API routes requests to the API Lambda.
- A private VPC with two private subnets, security groups, and interface endpoints for Lambda invocation and Secrets Manager. Only the orchestrator Lambda is attached to the VPC. It has no general internet egress.
- An encrypted, non-public PostgreSQL RDS instance. The orchestrator is the only security-group client. RDS generates its master password and stores it in AWS Secrets Manager; the Lambda reads the secret at runtime. The application creates the `quote_state` table on its first database operation.
- The old DynamoDB quote-state table is retained under the same name, moved in Terraform state, protected from deletion, and no longer used by the application. No data migration from DynamoDB into PostgreSQL is performed: the new database starts empty. Export and migrate any quote history you need before switching production traffic.
- A private, encrypted, versioned S3 bucket reserved for embedding/vector files. No Lambda has access to it until application integration is implemented.
- A private, encrypted, versioned S3 bucket for Lambda ZIP packages.
- A private, encrypted, versioned S3 bucket for generated quote reports. The
  report-builder Lambda can upload objects to this bucket; reports are not
  publicly readable.

Interface VPC endpoints and RDS incur AWS charges. The default RDS instance is a small, single-AZ development configuration; set `postgres_multi_az = true` for higher availability after evaluating cost. Production environments also enable RDS deletion protection and require a final snapshot.

## Prerequisites

- Terraform 1.5 or later.
- Python 3.11 and pip.
- AWS credentials configured outside Terraform variables, for example with `aws configure` or an `AWS_PROFILE`.
- An AWS identity authorized to manage Lambda, API Gateway, IAM roles/policies (including `iam:PassRole`), VPC resources/endpoints/security groups, RDS, Secrets Manager, DynamoDB (for the retained legacy table), and S3.
- A globally unique S3 bucket name for `artifact_bucket_name`.

## Configure variables

From the repository root, copy the example to the ignored local variables file:

```powershell
Copy-Item terraform\terraform.tfvars.example terraform\terraform.tfvars
```

Edit `terraform\terraform.tfvars`. The example sets the AWS region, project/environment names, artifact bucket name, CORS origins, database sizing defaults, and optional vector/report bucket names. `artifact_bucket_name` is required and must be globally unique. Leave `vector_bucket_name` or `report_bucket_name` empty to have Terraform derive a name using the AWS account and region.

Add a Hugging Face access token to `function_environment` for each worker that uses the model. The default model is `openai/gpt-oss-20b`; optionally override it with `HF_MODEL`:

```hcl
function_environment = {
  researcher_orchestrator = {
    HF_TOKEN = "set-locally"
  }
  researcher_a = {
    HF_TOKEN = "set-locally"
  }
  researcher_b = {
    HF_TOKEN = "set-locally"
  }
  quoter_analyzer = {
    HF_TOKEN = "set-locally"
  }
  quoter_host = {
    HF_TOKEN = "set-locally"
  }
  report_builder = {
    HF_TOKEN = "set-locally"
  }
}
```

The Hugging Face access token is passed directly as the Lambda `HF_TOKEN` environment variable; do not put it in source control. The orchestrator's PostgreSQL host, database, port, and Secrets Manager ARN are injected by Terraform. Do not put RDS passwords in tfvars; they are generated and managed by RDS/Secrets Manager. Do not commit `terraform.tfvars`, credentials, ZIP artifacts, or Terraform state. Sensitive Lambda environment values are still present in Terraform state; use encrypted remote state with restricted access for shared or production deployments.

Set `api_allowed_origins` to the exact browser origin(s) that will call the API. It defaults to `http://localhost:3000`; replace/add the deployed frontend origin before using a browser-hosted UI. The current frontend does not yet consume `api_base_url`.

## Build and deploy

Run the package build from the repository root. Build again after changing a project's source or dependencies:

```powershell
python terraform\package_lambdas.py
```

To package only selected projects:

```powershell
python terraform\package_lambdas.py --function api --function researcher_orchestrator
```

Then run Terraform from `terraform`:

```powershell
Set-Location terraform
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan
terraform apply
```

Terraform automatically loads `terraform.tfvars` from this directory. Review the plan before applying, especially the new RDS/VPC resources, the orchestrator Lambda/role rename, and the retained DynamoDB state. The orchestrator rename replaces the named AWS Lambda and IAM role; Terraform creates the replacements before deleting the old resources, but review downtime and permissions in the plan. After deployment, get the HTTP API URL with:

```powershell
terraform output -raw api_base_url
```

Other useful outputs include `lambda_function_names`, `postgres_endpoint`, `postgres_database_name`, and `vector_bucket_name`. The database endpoint is private and can only be reached from the orchestrator's VPC security group; it is not a public connection address.

## Operational cautions

- The API currently has no authentication. Restrict access or implement an authorizer before production use.
- DynamoDB quote records are not copied into PostgreSQL. Keep the retained table until any required export/migration is complete.
- The S3 embeddings bucket has no application IAM access or vector search implementation yet.
- RDS's generated password is not supplied in a local variables file. The orchestrator needs Secrets Manager access and the VPC's private interface endpoints to reach AWS services.
- The versioned artifact, vector, and report buckets may need their object versions emptied before destruction. The legacy DynamoDB table has `prevent_destroy`; remove that protection only after deliberately handling retained data.
