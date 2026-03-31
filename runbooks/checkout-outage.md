# Runbook: Checkout Service Outage

## Overview
- **Service:** checkout-service
- **Severity:** P1 (revenue-impacting)
- **SLO:** 99.95% availability, p99 latency < 200ms
- **On-Call Team:** Commerce SRE

## Detection
- Alert: `CheckoutAvailabilityBreach` or `CheckoutLatencyP99Critical`
- Dashboard: Commerce Platform SRE Dashboard > Checkout panels
- Datadog APM: checkout-service trace errors

## Triage (First 5 minutes)

### 1. Assess Impact
```bash
# Check current error rate
kubectl -n commerce logs -l app=checkout-service --tail=100 | grep ERROR

# Check pod status
kubectl -n commerce get pods -l app=checkout-service

# Check recent deployments
kubectl -n commerce rollout history deployment/checkout-service
```

### 2. Check Dependencies
```bash
# Payment service health
curl -s http://payment-service.commerce:8080/healthz/ready

# Catalog service health
curl -s http://catalog-service.commerce:8080/healthz/ready

# Database connectivity
kubectl -n commerce exec -it deploy/checkout-service -- /app/healthcheck --db
```

### 3. Check Infrastructure
```bash
# Node health
kubectl get nodes -o wide

# Resource pressure
kubectl top pods -n commerce -l app=checkout-service

# Recent events
kubectl -n commerce get events --sort-by=.lastTimestamp | tail -20
```

## Mitigation Actions

### If: Recent Deployment Caused Issue
```bash
# Rollback to previous version
kubectl -n commerce rollout undo deployment/checkout-service

# Verify rollback
kubectl -n commerce rollout status deployment/checkout-service
```

### If: Downstream Dependency Down
- Check circuit breaker status in Grafana
- Verify bulkhead limits are not exhausted
- Consider enabling degraded mode (cached responses)

### If: Resource Exhaustion
```bash
# Scale up immediately
kubectl -n commerce scale deployment/checkout-service --replicas=20

# Check HPA status
kubectl -n commerce get hpa checkout-hpa
```

### If: Database Issues
- Check RDS metrics in CloudWatch
- Verify connection pool utilisation
- Consider read replica failover

## Communication Template
```
[P1] Checkout Service Degraded
Impact: Users unable to complete purchases
Start: <TIME>
Status: Investigating
Next update: <TIME + 15min>
```

## Post-Incident
1. Create post-mortem document within 48 hours
2. Schedule post-mortem review meeting
3. Track action items in JIRA
4. Update this runbook with new learnings
