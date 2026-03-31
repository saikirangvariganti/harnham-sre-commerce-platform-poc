# Runbook: Cross-Region Failover Procedure

## Overview
- **Scope:** Full region failover for commerce platform
- **Severity:** P1
- **RTO:** 60 seconds (automated), 5 minutes (manual)
- **RPO:** Near-zero (multi-region active-active)

## When to Trigger
- Complete region failure (all AZs down)
- Region-wide network partition
- Critical data centre incident affecting cloud provider region

## Pre-Requisites
- Secondary region (eu-west-1) EKS cluster is healthy
- Database replicas in secondary region are in sync
- DNS failover records are configured

## Automated Failover (Route53 Health Checks)

Route53 health checks monitor each region's commerce endpoint. If the primary
region fails 3 consecutive checks (15 seconds each), traffic automatically
routes to the secondary region.

### Verify Automated Failover Triggered
```bash
# Check Route53 health check status
aws route53 get-health-check-status --health-check-id $PRIMARY_HC_ID

# Verify DNS resolution points to secondary
dig commerce.example.com +short
```

## Manual Failover Procedure

### Step 1: Confirm Primary Region Is Down (2 minutes)
```bash
# Check primary cluster
kubectl --context commerce-prod-us-east-1 get nodes
kubectl --context commerce-prod-us-east-1 get pods -n commerce

# Check from secondary region
kubectl --context commerce-prod-eu-west-1 exec deploy/healthcheck -- \
  curl -s -o /dev/null -w "%{http_code}" https://us-east-1.commerce.internal/healthz
```

### Step 2: Scale Secondary Region (1 minute)
```bash
# Scale up secondary region to handle full traffic
kubectl --context commerce-prod-eu-west-1 -n commerce \
  scale deployment checkout-service --replicas=15
kubectl --context commerce-prod-eu-west-1 -n commerce \
  scale deployment payment-service --replicas=15
kubectl --context commerce-prod-eu-west-1 -n commerce \
  scale deployment catalog-service --replicas=20

# Verify pods are running
kubectl --context commerce-prod-eu-west-1 -n commerce get pods
```

### Step 3: Switch DNS (1 minute)
```bash
# Update Route53 to point to secondary
aws route53 change-resource-record-sets \
  --hosted-zone-id $ZONE_ID \
  --change-batch '{
    "Changes": [{
      "Action": "UPSERT",
      "ResourceRecordSet": {
        "Name": "commerce.example.com",
        "Type": "A",
        "AliasTarget": {
          "HostedZoneId": "'$EU_ALB_ZONE'",
          "DNSName": "'$EU_ALB_DNS'",
          "EvaluateTargetHealth": true
        }
      }
    }]
  }'
```

### Step 4: Verify Traffic Flowing to Secondary
```bash
# Monitor request rate in secondary
kubectl --context commerce-prod-eu-west-1 -n commerce \
  top pods -l tier=frontend

# Check Grafana dashboard for traffic shift
# Dashboard: Commerce Platform SRE Dashboard > Request Rate panel
```

## Failback Procedure
1. Confirm primary region is healthy
2. Scale primary back to normal capacity
3. Gradually shift traffic back (10% -> 25% -> 50% -> 100%)
4. Scale down secondary to normal capacity
5. Document in post-mortem

## Communication
```
[MAJOR INCIDENT] Commerce Platform Region Failover
Affected: All commerce services
Impact: Brief interruption during failover (<60s)
Status: Traffic routed to secondary region
```
