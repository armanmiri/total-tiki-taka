terraform {
  required_version = ">= 1.6"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.40"
    }
  }

  # Recommended: store state in S3 + DynamoDB lock. Fill in and uncomment once
  # you create the bucket/table in your account.
  # backend "s3" {
  #   bucket         = "total-tiki-taka-tfstate"
  #   key            = "prod/terraform.tfstate"
  #   region         = "us-west-2"
  #   dynamodb_table = "total-tiki-taka-tflock"
  #   encrypt        = true
  # }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project   = "total-tiki-taka"
      ManagedBy = "terraform"
      Owner     = "arman"
    }
  }
}
