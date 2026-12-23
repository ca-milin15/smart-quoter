moved {
  from = aws_dynamodb_table.quote_state
  to   = aws_dynamodb_table.legacy_quote_state
}

resource "aws_dynamodb_table" "legacy_quote_state" {
  name                        = "${local.name_prefix}-quote-state"
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "quote_id"
  deletion_protection_enabled = true

  attribute {
    name = "quote_id"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  lifecycle {
    prevent_destroy = true
  }

  tags = merge(local.common_tags, { Purpose = "Retained legacy quote state" })
}

resource "aws_db_subnet_group" "postgres" {
  name       = "${local.name_prefix}-postgres"
  subnet_ids = aws_subnet.private[*].id

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-postgres" })
}

resource "aws_db_instance" "postgres" {
  identifier                  = "${local.name_prefix}-quotes"
  engine                      = "postgres"
  engine_version              = var.postgres_engine_version
  instance_class              = var.postgres_instance_class
  allocated_storage           = var.postgres_allocated_storage
  max_allocated_storage       = var.postgres_max_allocated_storage
  storage_type                = "gp3"
  storage_encrypted           = true
  db_name                     = var.postgres_database_name
  username                    = var.postgres_master_username
  manage_master_user_password = true
  port                        = var.postgres_port
  db_subnet_group_name        = aws_db_subnet_group.postgres.name
  vpc_security_group_ids      = [aws_security_group.postgres.id]
  publicly_accessible         = false
  backup_retention_period     = var.postgres_backup_retention_days
  multi_az                    = var.postgres_multi_az
  auto_minor_version_upgrade  = true
  deletion_protection         = var.environment == "prod"
  skip_final_snapshot         = var.environment != "prod"
  final_snapshot_identifier   = var.environment == "prod" ? "${local.name_prefix}-quotes-final" : null
  copy_tags_to_snapshot       = true

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-quotes" })
}
