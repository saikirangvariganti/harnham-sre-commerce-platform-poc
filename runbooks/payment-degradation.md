# Runbook: Payment Service Degradation

## Overview
- **Service:** payment-service
- **Severity:** P1 (direct revenue loss)
- **SLO:** 99.99% availability, p99 latency < 300ms, error rate < 0.01%
- **On-Call Team:** Commerce SRE + Payments Team

## Detection
- Alert: `PaymentAvailabilityBreach` or `PaymentLatencyP99High`
- Dashboard: Commerce Platform SRE Dashboard > Payment panels

## Triage (First 3 minutes)

### 1. Confirm Payment Processing Status
```bash
# Check payment success rate
kubectl -n commerce logs -l app=payment-service --tail=50 | grep -E "payment_(success|failure)"

# Check circuit breaker state to payment gateway
kubectl -n commerce exec deploy/payment-service -- curl -s localhost:8080/internal/circuit-breakers
```

### 2. Identify Failure Pattern
- **Timeout errors:** Payment gateway slow — check gateway status page
- **4xx errors:** Validation failures — likely client-side issue
- **5xx errors:** Internal failure — check logs for stack traces
- **Connection refused:** Gateway down — check circuit breaker

### 3. Check External Dependencies
- Payment gateway status page
- Bank API health
- Currency conversion service

## Mitigation

### If: Payment Gateway Timeout
```bash
# Increase timeout temporarily
kubectl -n commerce set env deployment/payment-service GATEWAY_TIMEOUT=10s

# Enable retry with longer backoff
kubectl -n commerce set env deployment/payment-service RETRY_BACKOFF_MS=500
```

### If: High Load / Resource Exhaustion
```bash
# Scale payment service
kubectl -n commerce scale deployment/payment-service --replicas=15

# Verify PDB allows scaling
kubectl -n commerce get pdb payment-pdb
```

### If: Need to Fail Over Region
```bash
# Route traffic to secondary region
# Update Route53 weighted routing
aws route53 change-resource-record-sets --hosted-zone-id $ZONE_ID \
  --change-batch file://failover-to-eu-west-1.json
```

## Escalation
- **After 5 min unresolved:** Page Payments Team lead
- **After 15 min unresolved:** Page VP Engineering
- **Revenue loss >$100k/min:** Activate major incident process

## Post-Incident
1. Calculate revenue impact (transaction failure rate * average order value)
2. Post-mortem within 24 hours (P1 payment incidents)
3. Update SLO targets if needed
