data "aws_availability_zones" "available" {
  state = "available"
}

locals {
  private_availability_zones = slice(data.aws_availability_zones.available.names, 0, 2)
}

resource "aws_vpc" "application" {
  cidr_block           = var.vpc_cidr
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-vpc" })
}

resource "aws_subnet" "private" {
  count = length(local.private_availability_zones)

  vpc_id                  = aws_vpc.application.id
  cidr_block              = cidrsubnet(var.vpc_cidr, 8, count.index + 1)
  availability_zone       = local.private_availability_zones[count.index]
  map_public_ip_on_launch = false

  tags = merge(local.common_tags, {
    Name = "${local.name_prefix}-private-${local.private_availability_zones[count.index]}"
  })
}

resource "aws_security_group" "orchestrator_lambda" {
  name        = "${local.name_prefix}-orchestrator"
  description = "Egress for the orchestrator Lambda to PostgreSQL and AWS service endpoints."
  vpc_id      = aws_vpc.application.id
  egress      = []

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-orchestrator" })
}

resource "aws_security_group" "postgres" {
  name        = "${local.name_prefix}-postgres"
  description = "Allow PostgreSQL connections only from the orchestrator Lambda."
  vpc_id      = aws_vpc.application.id
  egress      = []

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-postgres" })
}

resource "aws_security_group" "service_endpoints" {
  name        = "${local.name_prefix}-service-endpoints"
  description = "Allow HTTPS from the orchestrator Lambda to AWS service endpoints."
  vpc_id      = aws_vpc.application.id
  egress      = []

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-service-endpoints" })
}

resource "aws_vpc_security_group_egress_rule" "orchestrator_postgres" {
  security_group_id            = aws_security_group.orchestrator_lambda.id
  referenced_security_group_id = aws_security_group.postgres.id
  ip_protocol                  = "tcp"
  from_port                    = var.postgres_port
  to_port                      = var.postgres_port
  description                  = "PostgreSQL to quote-state database."
}

resource "aws_vpc_security_group_egress_rule" "orchestrator_endpoints" {
  security_group_id            = aws_security_group.orchestrator_lambda.id
  referenced_security_group_id = aws_security_group.service_endpoints.id
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  description                  = "HTTPS to Lambda and Secrets Manager endpoints."
}

resource "aws_vpc_security_group_ingress_rule" "postgres_from_orchestrator" {
  security_group_id            = aws_security_group.postgres.id
  referenced_security_group_id = aws_security_group.orchestrator_lambda.id
  ip_protocol                  = "tcp"
  from_port                    = var.postgres_port
  to_port                      = var.postgres_port
  description                  = "PostgreSQL from orchestrator Lambda."
}

resource "aws_vpc_security_group_ingress_rule" "endpoints_from_orchestrator" {
  security_group_id            = aws_security_group.service_endpoints.id
  referenced_security_group_id = aws_security_group.orchestrator_lambda.id
  ip_protocol                  = "tcp"
  from_port                    = 443
  to_port                      = 443
  description                  = "HTTPS from orchestrator Lambda."
}

resource "aws_vpc_endpoint" "lambda" {
  vpc_id              = aws_vpc.application.id
  service_name        = "com.amazonaws.${var.aws_region}.lambda"
  vpc_endpoint_type   = "Interface"
  private_dns_enabled = true
  subnet_ids          = aws_subnet.private[*].id
  security_group_ids  = [aws_security_group.service_endpoints.id]

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-lambda-endpoint" })
}

resource "aws_vpc_endpoint" "secrets_manager" {
  vpc_id              = aws_vpc.application.id
  service_name        = "com.amazonaws.${var.aws_region}.secretsmanager"
  vpc_endpoint_type   = "Interface"
  private_dns_enabled = true
  subnet_ids          = aws_subnet.private[*].id
  security_group_ids  = [aws_security_group.service_endpoints.id]

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-secrets-endpoint" })
}

resource "aws_iam_role_policy_attachment" "orchestrator_vpc_access" {
  role       = aws_iam_role.function["researcher_orchestrator"].name
  policy_arn = "arn:${data.aws_partition.current.partition}:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}
