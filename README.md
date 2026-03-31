# Commerce Platform SRE POC

Site Reliability Engineering proof-of-concept for a high-traffic commerce platform (PlayStation Network commerce services context). Demonstrates multi-region Kubernetes infrastructure, commerce service resilience patterns, SLO-driven observability, and incident management practices.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                    Multi-Region EKS                      │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ us-east-1│  │eu-west-1 │  │ap-south-1│              │
│  │  EKS     │  │  EKS     │  │  EKS     │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
│       │              │              │                    │
│  ┌────┴──────────────┴──────────────┴────┐              │
│  │     Commerce Microservices            │              │
│  │  ┌─────────┐ ┌──────────┐ ┌────────┐ │              │
│  │  │ Checkout│ │ Catalog  │ │Payment │ │              │
│  │  │ Service │ │ Service  │ │Service │ │              │
│  │  └────┬────┘ └────┬─────┘ └───┬────┘ │              │
│  │       │           │           │       │              │
│  │  ┌────┴───────────┴───────────┴────┐  │              │
│  │  │  Circuit Breaker / Bulkhead     │  │              │
│  │  │  Retry with Exponential Backoff │  │              │
│  │  └────────────────────────────────┘   │              │
│  └───────────────────────────────────────┘              │
│                                                          │
│  ┌─────────────────────────────────────┐                │
│  │ Observability Stack                 │                │
│  │ Prometheus → Grafana → Datadog      │                │
│  │ SLO Alerts: Latency/Avail/ErrorRate │                │
│  └─────────────────────────────────────┘                │
└─────────────────────────────────────────────────────────┘
```

## Components

### Terraform Infrastructure (`terraform/`)
- Multi-region EKS cluster provisioning (us-east-1, eu-west-1, ap-south-1)
- VPC with public/private subnets, NAT gateways, cross-region peering
- Monitoring infrastructure (Prometheus operator, Grafana)

### Kubernetes Configs (`kubernetes/`)
- Commerce microservice deployments (checkout, catalog, payment)
- HPA + VPA + PodDisruptionBudget for high-traffic scaling
- Rolling update strategies with readiness gates

### Resilience Patterns (`resilience/`)
- Circuit breaker implementation (Go)
- Retry with exponential backoff and jitter
- Bulkhead isolation pattern

### Observability (`observability/`)
- Prometheus alerting rules for commerce SLOs
- Grafana dashboard JSON models for commerce health
- SLO/SLI definitions (latency p99, availability, error rate)

### Incident Runbooks (`runbooks/`)
- Commerce checkout outage runbook
- Payment service degradation runbook
- Cross-region failover procedure

### Tests (`tests/`)
- Terraform validation tests
- Kubernetes manifest tests
- Resilience pattern unit tests
- SLO alerting rule tests

## Tech Stack
- **Infrastructure:** Terraform, AWS EKS, VPC
- **Orchestration:** Kubernetes, Helm, HPA/VPA/PDB
- **Resilience:** Go (circuit breaker, retry, bulkhead)
- **Observability:** Prometheus, Grafana, Datadog
- **CI/CD:** GitHub Actions with canary deployment safety
- **Languages:** Go, Python, HCL, YAML

## Quick Start

```bash
# Validate Terraform
cd terraform/environments/prod
terraform init && terraform validate

# Run tests
cd tests
python -m pytest -v

# Apply Kubernetes configs
kubectl apply -f kubernetes/
```

## SLO Targets

| Service   | Latency (p99) | Availability | Error Rate |
|-----------|--------------|--------------|------------|
| Checkout  | < 200ms      | 99.95%       | < 0.1%     |
| Catalog   | < 150ms      | 99.99%       | < 0.05%    |
| Payment   | < 300ms      | 99.99%       | < 0.01%    |

## Author
Sai Kiran Goud Variganti — [GitHub](https://github.com/saikirangvariganti)
