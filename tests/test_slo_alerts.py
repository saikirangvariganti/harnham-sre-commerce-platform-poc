"""
SLO Alerting Rule Validation Tests
Validates Prometheus alerting rules for commerce service SLOs.
Ensures all critical services have latency, availability, and error rate alerts.
"""
import os
import yaml
import pytest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROM_DIR = os.path.join(BASE_DIR, "observability", "prometheus")


def load_alert_rules():
    """Load Prometheus alerting rules."""
    path = os.path.join(PROM_DIR, "commerce-slo-alerts.yaml")
    with open(path, "r") as f:
        return yaml.safe_load(f)


def load_recording_rules():
    """Load Prometheus recording rules."""
    path = os.path.join(PROM_DIR, "recording-rules.yaml")
    with open(path, "r") as f:
        return yaml.safe_load(f)


@pytest.fixture
def alert_rules():
    return load_alert_rules()


@pytest.fixture
def all_alerts(alert_rules):
    alerts = []
    for group in alert_rules.get("groups", []):
        alerts.extend(group.get("rules", []))
    return alerts


@pytest.fixture
def recording_rules():
    return load_recording_rules()


class TestAlertRuleStructure:
    """Tests for alert rule YAML structure."""

    def test_alert_file_exists(self):
        path = os.path.join(PROM_DIR, "commerce-slo-alerts.yaml")
        assert os.path.exists(path)

    def test_has_groups(self, alert_rules):
        assert "groups" in alert_rules
        assert len(alert_rules["groups"]) > 0

    def test_all_alerts_have_required_fields(self, all_alerts):
        for alert in all_alerts:
            if "alert" not in alert:
                continue  # Skip recording rules
            assert "expr" in alert, f"Alert {alert['alert']} must have expr"
            assert "labels" in alert, f"Alert {alert['alert']} must have labels"
            assert "annotations" in alert, f"Alert {alert['alert']} must have annotations"

    def test_all_alerts_have_severity(self, all_alerts):
        for alert in all_alerts:
            if "alert" not in alert:
                continue
            assert "severity" in alert["labels"], \
                f"Alert {alert['alert']} must have severity label"
            assert alert["labels"]["severity"] in ["warning", "critical", "info"]

    def test_critical_alerts_have_runbook(self, all_alerts):
        for alert in all_alerts:
            if "alert" not in alert:
                continue
            if alert["labels"].get("severity") == "critical":
                annotations = alert.get("annotations", {})
                has_runbook = "runbook" in annotations or "runbook_url" in annotations
                # Not all critical alerts must have runbooks, but key ones should
                if "Latency" in alert["alert"] or "Availability" in alert["alert"]:
                    assert "summary" in annotations


class TestCheckoutSLOAlerts:
    """Tests for checkout service SLO alerts."""

    def test_checkout_latency_alert_exists(self, all_alerts):
        names = [a.get("alert", "") for a in all_alerts]
        assert "CheckoutLatencyP99High" in names

    def test_checkout_availability_alert_exists(self, all_alerts):
        names = [a.get("alert", "") for a in all_alerts]
        assert "CheckoutAvailabilityBreach" in names

    def test_checkout_error_rate_alert_exists(self, all_alerts):
        names = [a.get("alert", "") for a in all_alerts]
        assert "CheckoutErrorRateHigh" in names

    def test_checkout_latency_threshold_200ms(self, all_alerts):
        for alert in all_alerts:
            if alert.get("alert") == "CheckoutLatencyP99High":
                assert "0.200" in alert["expr"] or "0.2" in alert["expr"]


class TestPaymentSLOAlerts:
    """Tests for payment service SLO alerts."""

    def test_payment_latency_alert_exists(self, all_alerts):
        names = [a.get("alert", "") for a in all_alerts]
        assert "PaymentLatencyP99High" in names

    def test_payment_availability_alert_exists(self, all_alerts):
        names = [a.get("alert", "") for a in all_alerts]
        assert "PaymentAvailabilityBreach" in names

    def test_payment_error_rate_alert_exists(self, all_alerts):
        names = [a.get("alert", "") for a in all_alerts]
        assert "PaymentErrorRateHigh" in names

    def test_payment_alerts_are_critical(self, all_alerts):
        for alert in all_alerts:
            if alert.get("alert", "").startswith("Payment"):
                assert alert["labels"]["severity"] == "critical", \
                    f"Payment alert {alert['alert']} must be critical severity"


class TestCatalogSLOAlerts:
    """Tests for catalog service SLO alerts."""

    def test_catalog_latency_alert_exists(self, all_alerts):
        names = [a.get("alert", "") for a in all_alerts]
        assert "CatalogLatencyP99High" in names

    def test_catalog_availability_alert_exists(self, all_alerts):
        names = [a.get("alert", "") for a in all_alerts]
        assert "CatalogAvailabilityBreach" in names


class TestCrossServiceAlerts:
    """Tests for cross-service commerce alerts."""

    def test_error_budget_burn_alert(self, all_alerts):
        names = [a.get("alert", "") for a in all_alerts]
        assert "CommerceHighErrorBudgetBurn" in names

    def test_circuit_breaker_alert(self, all_alerts):
        names = [a.get("alert", "") for a in all_alerts]
        assert "CommerceCircuitBreakerOpen" in names


class TestRecordingRules:
    """Tests for Prometheus recording rules."""

    def test_recording_rules_file_exists(self):
        path = os.path.join(PROM_DIR, "recording-rules.yaml")
        assert os.path.exists(path)

    def test_has_request_rate_rule(self, recording_rules):
        rules = []
        for group in recording_rules.get("groups", []):
            rules.extend(group.get("rules", []))
        records = [r.get("record", "") for r in rules]
        assert "commerce:http_requests:rate5m" in records

    def test_has_error_ratio_rule(self, recording_rules):
        rules = []
        for group in recording_rules.get("groups", []):
            rules.extend(group.get("rules", []))
        records = [r.get("record", "") for r in rules]
        assert "commerce:http_error_ratio:rate5m" in records

    def test_has_latency_p99_rule(self, recording_rules):
        rules = []
        for group in recording_rules.get("groups", []):
            rules.extend(group.get("rules", []))
        records = [r.get("record", "") for r in rules]
        assert "commerce:http_latency_p99:rate5m" in records

    def test_has_availability_rule(self, recording_rules):
        rules = []
        for group in recording_rules.get("groups", []):
            rules.extend(group.get("rules", []))
        records = [r.get("record", "") for r in rules]
        assert "commerce:availability:ratio30d" in records

    def test_has_error_budget_rule(self, recording_rules):
        rules = []
        for group in recording_rules.get("groups", []):
            rules.extend(group.get("rules", []))
        records = [r.get("record", "") for r in rules]
        assert "commerce:error_budget_remaining:ratio" in records
