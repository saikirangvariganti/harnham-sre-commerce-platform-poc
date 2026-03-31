# Monitoring Infrastructure Module
# Deploys Prometheus operator and Grafana via Helm
# for commerce platform observability.

variable "cluster_name" {
  description = "EKS cluster name"
  type        = string
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "prod"
}

variable "prometheus_retention" {
  description = "Prometheus data retention period"
  type        = string
  default     = "30d"
}

variable "grafana_admin_password" {
  description = "Grafana admin password"
  type        = string
  sensitive   = true
}

resource "helm_release" "prometheus_operator" {
  name             = "prometheus-operator"
  repository       = "https://prometheus-community.github.io/helm-charts"
  chart            = "kube-prometheus-stack"
  namespace        = "monitoring"
  create_namespace = true
  version          = "56.6.2"

  set {
    name  = "prometheus.prometheusSpec.retention"
    value = var.prometheus_retention
  }

  set {
    name  = "prometheus.prometheusSpec.storageSpec.volumeClaimTemplate.spec.resources.requests.storage"
    value = "100Gi"
  }

  set {
    name  = "grafana.adminPassword"
    value = var.grafana_admin_password
  }

  set {
    name  = "grafana.persistence.enabled"
    value = "true"
  }

  set {
    name  = "grafana.persistence.size"
    value = "10Gi"
  }

  set {
    name  = "alertmanager.alertmanagerSpec.retention"
    value = "120h"
  }

  values = [
    yamlencode({
      prometheus = {
        prometheusSpec = {
          additionalScrapeConfigs = [
            {
              job_name        = "commerce-services"
              scrape_interval = "15s"
              kubernetes_sd_configs = [{
                role = "pod"
                namespaces = {
                  names = ["commerce"]
                }
              }]
              relabel_configs = [{
                source_labels = ["__meta_kubernetes_pod_annotation_prometheus_io_scrape"]
                action        = "keep"
                regex         = "true"
              }]
            }
          ]
        }
      }
    })
  ]
}

resource "helm_release" "datadog" {
  name             = "datadog"
  repository       = "https://helm.datadoghq.com"
  chart            = "datadog"
  namespace        = "monitoring"
  create_namespace = false
  version          = "3.51.0"

  set_sensitive {
    name  = "datadog.apiKey"
    value = "PLACEHOLDER_API_KEY"
  }

  set {
    name  = "datadog.logs.enabled"
    value = "true"
  }

  set {
    name  = "datadog.apm.enabled"
    value = "true"
  }

  set {
    name  = "datadog.processAgent.enabled"
    value = "true"
  }

  depends_on = [helm_release.prometheus_operator]
}

output "prometheus_namespace" {
  value = "monitoring"
}

output "grafana_url" {
  value = "http://prometheus-operator-grafana.monitoring.svc.cluster.local"
}
