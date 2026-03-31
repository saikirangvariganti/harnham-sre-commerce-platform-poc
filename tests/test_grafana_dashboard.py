"""
Grafana Dashboard Validation Tests
Validates dashboard JSON model for commerce platform monitoring.
"""
import json
import os
import pytest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAFANA_DIR = os.path.join(BASE_DIR, "observability", "grafana")


@pytest.fixture
def dashboard():
    path = os.path.join(GRAFANA_DIR, "commerce-dashboard.json")
    with open(path, "r") as f:
        data = json.load(f)
    return data.get("dashboard", data)


class TestDashboardStructure:
    """Tests for Grafana dashboard structure."""

    def test_dashboard_file_exists(self):
        path = os.path.join(GRAFANA_DIR, "commerce-dashboard.json")
        assert os.path.exists(path)

    def test_dashboard_has_valid_json(self):
        path = os.path.join(GRAFANA_DIR, "commerce-dashboard.json")
        with open(path, "r") as f:
            data = json.load(f)
        assert isinstance(data, dict)

    def test_dashboard_has_title(self, dashboard):
        assert "title" in dashboard
        assert len(dashboard["title"]) > 0

    def test_dashboard_has_panels(self, dashboard):
        assert "panels" in dashboard
        assert len(dashboard["panels"]) >= 5, "Dashboard must have at least 5 panels"

    def test_dashboard_has_refresh(self, dashboard):
        assert "refresh" in dashboard

    def test_dashboard_has_tags(self, dashboard):
        assert "tags" in dashboard
        assert "commerce" in dashboard["tags"]
        assert "sre" in dashboard["tags"]


class TestDashboardPanels:
    """Tests for individual dashboard panels."""

    @pytest.fixture
    def panels(self, dashboard):
        return dashboard["panels"]

    def test_has_request_rate_panel(self, panels):
        titles = [p["title"] for p in panels]
        assert any("Request Rate" in t for t in titles)

    def test_has_error_rate_panel(self, panels):
        titles = [p["title"] for p in panels]
        assert any("Error Rate" in t for t in titles)

    def test_has_checkout_latency_panel(self, panels):
        titles = [p["title"] for p in panels]
        assert any("Checkout" in t and "Latency" in t for t in titles)

    def test_has_payment_latency_panel(self, panels):
        titles = [p["title"] for p in panels]
        assert any("Payment" in t and "Latency" in t for t in titles)

    def test_has_availability_panel(self, panels):
        titles = [p["title"] for p in panels]
        assert any("Availability" in t for t in titles)

    def test_has_error_budget_panel(self, panels):
        titles = [p["title"] for p in panels]
        assert any("Error Budget" in t for t in titles)

    def test_has_circuit_breaker_panel(self, panels):
        titles = [p["title"] for p in panels]
        assert any("Circuit Breaker" in t for t in titles)

    def test_all_panels_have_targets(self, panels):
        for panel in panels:
            assert "targets" in panel, f"Panel '{panel['title']}' must have targets"
            assert len(panel["targets"]) > 0

    def test_all_panels_have_grid_position(self, panels):
        for panel in panels:
            assert "gridPos" in panel, f"Panel '{panel['title']}' must have gridPos"
