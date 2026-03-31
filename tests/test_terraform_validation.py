"""
Terraform Configuration Validation Tests
Validates HCL structure, required variables, outputs, and best practices
for the multi-region commerce platform infrastructure.
"""
import json
import os
import re
import pytest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TF_DIR = os.path.join(BASE_DIR, "terraform")


def read_tf_file(path):
    """Read a Terraform file and return its contents."""
    full_path = os.path.join(TF_DIR, path)
    with open(full_path, "r") as f:
        return f.read()


class TestVPCModule:
    """Tests for the VPC Terraform module."""

    def test_vpc_module_exists(self):
        path = os.path.join(TF_DIR, "modules", "vpc", "main.tf")
        assert os.path.exists(path), "VPC module main.tf must exist"

    def test_vpc_has_required_variables(self):
        content = read_tf_file("modules/vpc/main.tf")
        required_vars = ["region", "vpc_cidr", "availability_zones"]
        for var in required_vars:
            assert f'variable "{var}"' in content, f"VPC module must define variable '{var}'"

    def test_vpc_creates_private_subnets(self):
        content = read_tf_file("modules/vpc/main.tf")
        assert 'resource "aws_subnet" "private"' in content, "VPC must create private subnets"

    def test_vpc_creates_public_subnets(self):
        content = read_tf_file("modules/vpc/main.tf")
        assert 'resource "aws_subnet" "public"' in content, "VPC must create public subnets"

    def test_vpc_creates_nat_gateway(self):
        content = read_tf_file("modules/vpc/main.tf")
        assert 'resource "aws_nat_gateway"' in content, "VPC must create NAT gateways"

    def test_vpc_has_kubernetes_tags(self):
        content = read_tf_file("modules/vpc/main.tf")
        assert "kubernetes.io/role" in content, "Subnets must have Kubernetes tags"

    def test_vpc_outputs_subnet_ids(self):
        content = read_tf_file("modules/vpc/main.tf")
        assert 'output "private_subnet_ids"' in content
        assert 'output "public_subnet_ids"' in content
        assert 'output "vpc_id"' in content


class TestEKSModule:
    """Tests for the EKS Terraform module."""

    def test_eks_module_exists(self):
        path = os.path.join(TF_DIR, "modules", "eks", "main.tf")
        assert os.path.exists(path), "EKS module main.tf must exist"

    def test_eks_has_required_variables(self):
        content = read_tf_file("modules/eks/main.tf")
        required_vars = ["cluster_name", "vpc_id", "subnet_ids"]
        for var in required_vars:
            assert f'variable "{var}"' in content, f"EKS module must define variable '{var}'"

    def test_eks_creates_cluster(self):
        content = read_tf_file("modules/eks/main.tf")
        assert 'resource "aws_eks_cluster"' in content, "EKS module must create cluster"

    def test_eks_creates_node_group(self):
        content = read_tf_file("modules/eks/main.tf")
        assert 'resource "aws_eks_node_group"' in content, "EKS module must create node group"

    def test_eks_enables_logging(self):
        content = read_tf_file("modules/eks/main.tf")
        assert "enabled_cluster_log_types" in content, "EKS must enable audit logging"
        assert '"audit"' in content, "EKS must enable audit logs"

    def test_eks_has_autoscaling(self):
        content = read_tf_file("modules/eks/main.tf")
        assert "scaling_config" in content, "Node group must have scaling config"
        assert "max_size" in content

    def test_eks_has_iam_roles(self):
        content = read_tf_file("modules/eks/main.tf")
        assert 'resource "aws_iam_role" "cluster"' in content
        assert 'resource "aws_iam_role" "node"' in content

    def test_eks_has_security_group(self):
        content = read_tf_file("modules/eks/main.tf")
        assert 'resource "aws_security_group"' in content

    def test_eks_outputs_endpoint(self):
        content = read_tf_file("modules/eks/main.tf")
        assert 'output "cluster_endpoint"' in content
        assert 'output "cluster_name"' in content


class TestMonitoringModule:
    """Tests for the Monitoring Terraform module."""

    def test_monitoring_module_exists(self):
        path = os.path.join(TF_DIR, "modules", "monitoring", "main.tf")
        assert os.path.exists(path)

    def test_monitoring_deploys_prometheus(self):
        content = read_tf_file("modules/monitoring/main.tf")
        assert "prometheus" in content.lower(), "Must deploy Prometheus"

    def test_monitoring_deploys_grafana(self):
        content = read_tf_file("modules/monitoring/main.tf")
        assert "grafana" in content.lower(), "Must deploy Grafana"

    def test_monitoring_deploys_datadog(self):
        content = read_tf_file("modules/monitoring/main.tf")
        assert "datadog" in content.lower(), "Must deploy Datadog"

    def test_monitoring_sensitive_password(self):
        content = read_tf_file("modules/monitoring/main.tf")
        assert "sensitive" in content, "Grafana password must be marked sensitive"


class TestProdEnvironment:
    """Tests for the production environment configuration."""

    def test_prod_main_exists(self):
        path = os.path.join(TF_DIR, "environments", "prod", "main.tf")
        assert os.path.exists(path)

    def test_prod_uses_three_regions(self):
        content = read_tf_file("environments/prod/main.tf")
        assert "us-east-1" in content
        assert "eu-west-1" in content
        assert "ap-south-1" in content

    def test_prod_has_remote_state(self):
        content = read_tf_file("environments/prod/main.tf")
        assert 'backend "s3"' in content, "Prod must use remote state backend"
        assert "dynamodb_table" in content, "Must use DynamoDB for state locking"

    def test_prod_has_encryption(self):
        content = read_tf_file("environments/prod/main.tf")
        assert "encrypt" in content, "State must be encrypted"

    def test_prod_creates_three_eks_clusters(self):
        content = read_tf_file("environments/prod/main.tf")
        assert "eks_primary" in content
        assert "eks_secondary" in content
        assert "eks_tertiary" in content
