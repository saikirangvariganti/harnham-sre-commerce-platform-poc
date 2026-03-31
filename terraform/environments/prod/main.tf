# Production Environment - Multi-Region Commerce Platform
# Deploys EKS clusters across 3 regions for commerce workloads.

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.30"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.12"
    }
  }

  backend "s3" {
    bucket         = "commerce-platform-terraform-state"
    key            = "prod/terraform.tfstate"
    region         = "us-east-1"
    dynamodb_table = "terraform-locks"
    encrypt        = true
  }
}

locals {
  environment = "prod"
  regions = {
    primary   = "us-east-1"
    secondary = "eu-west-1"
    tertiary  = "ap-south-1"
  }
}

provider "aws" {
  region = local.regions.primary

  default_tags {
    tags = {
      Environment = local.environment
      Project     = "commerce-platform-sre"
      ManagedBy   = "terraform"
    }
  }
}

provider "aws" {
  alias  = "eu"
  region = local.regions.secondary
}

provider "aws" {
  alias  = "ap"
  region = local.regions.tertiary
}

# Primary Region (us-east-1)
module "vpc_primary" {
  source             = "../../modules/vpc"
  region             = local.regions.primary
  environment        = local.environment
  vpc_cidr           = "10.0.0.0/16"
  availability_zones = ["us-east-1a", "us-east-1b", "us-east-1c"]
}

module "eks_primary" {
  source           = "../../modules/eks"
  cluster_name     = "commerce-${local.environment}-${local.regions.primary}"
  vpc_id           = module.vpc_primary.vpc_id
  subnet_ids       = module.vpc_primary.private_subnet_ids
  environment      = local.environment
  node_desired_size = 15
  node_max_size     = 50
  node_min_size     = 5
}

module "monitoring_primary" {
  source                 = "../../modules/monitoring"
  cluster_name           = module.eks_primary.cluster_name
  environment            = local.environment
  grafana_admin_password = var.grafana_admin_password
}

# Secondary Region (eu-west-1)
module "vpc_secondary" {
  source             = "../../modules/vpc"
  region             = local.regions.secondary
  environment        = local.environment
  vpc_cidr           = "10.1.0.0/16"
  availability_zones = ["eu-west-1a", "eu-west-1b", "eu-west-1c"]

  providers = {
    aws = aws.eu
  }
}

module "eks_secondary" {
  source           = "../../modules/eks"
  cluster_name     = "commerce-${local.environment}-${local.regions.secondary}"
  vpc_id           = module.vpc_secondary.vpc_id
  subnet_ids       = module.vpc_secondary.private_subnet_ids
  environment      = local.environment
  node_desired_size = 10
  node_max_size     = 40
  node_min_size     = 3

  providers = {
    aws = aws.eu
  }
}

# Tertiary Region (ap-south-1)
module "vpc_tertiary" {
  source             = "../../modules/vpc"
  region             = local.regions.tertiary
  environment        = local.environment
  vpc_cidr           = "10.2.0.0/16"
  availability_zones = ["ap-south-1a", "ap-south-1b", "ap-south-1c"]

  providers = {
    aws = aws.ap
  }
}

module "eks_tertiary" {
  source           = "../../modules/eks"
  cluster_name     = "commerce-${local.environment}-${local.regions.tertiary}"
  vpc_id           = module.vpc_tertiary.vpc_id
  subnet_ids       = module.vpc_tertiary.private_subnet_ids
  environment      = local.environment
  node_desired_size = 8
  node_max_size     = 30
  node_min_size     = 3

  providers = {
    aws = aws.ap
  }
}

variable "grafana_admin_password" {
  description = "Grafana admin password"
  type        = string
  sensitive   = true
}

output "primary_cluster_endpoint" {
  value = module.eks_primary.cluster_endpoint
}

output "secondary_cluster_endpoint" {
  value = module.eks_secondary.cluster_endpoint
}

output "tertiary_cluster_endpoint" {
  value = module.eks_tertiary.cluster_endpoint
}
