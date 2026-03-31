"""
Kubernetes Manifest Validation Tests
Validates YAML structure, resource limits, health checks, and SRE
best practices for commerce service deployments.
"""
import os
import yaml
import pytest

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K8S_DIR = os.path.join(BASE_DIR, "kubernetes")


def load_yaml(path):
    """Load a YAML file, handling multi-document files."""
    full_path = os.path.join(K8S_DIR, path)
    with open(full_path, "r") as f:
        return list(yaml.safe_load_all(f))


def load_single_yaml(path):
    """Load a single-document YAML file."""
    full_path = os.path.join(K8S_DIR, path)
    with open(full_path, "r") as f:
        return yaml.safe_load(f)


class TestCheckoutDeployment:
    """Tests for checkout service deployment."""

    @pytest.fixture
    def deployment(self):
        return load_single_yaml("commerce/checkout-deployment.yaml")

    def test_has_replicas(self, deployment):
        assert deployment["spec"]["replicas"] >= 3, "Checkout must have >= 3 replicas"

    def test_has_resource_limits(self, deployment):
        container = deployment["spec"]["template"]["spec"]["containers"][0]
        assert "limits" in container["resources"], "Must define resource limits"
        assert "requests" in container["resources"], "Must define resource requests"

    def test_has_readiness_probe(self, deployment):
        container = deployment["spec"]["template"]["spec"]["containers"][0]
        assert "readinessProbe" in container, "Must have readiness probe"

    def test_has_liveness_probe(self, deployment):
        container = deployment["spec"]["template"]["spec"]["containers"][0]
        assert "livenessProbe" in container, "Must have liveness probe"

    def test_has_startup_probe(self, deployment):
        container = deployment["spec"]["template"]["spec"]["containers"][0]
        assert "startupProbe" in container, "Must have startup probe"

    def test_rolling_update_strategy(self, deployment):
        strategy = deployment["spec"]["strategy"]
        assert strategy["type"] == "RollingUpdate"
        assert strategy["rollingUpdate"]["maxUnavailable"] == 0, "Zero unavailable during rollout"

    def test_has_pod_anti_affinity(self, deployment):
        spec = deployment["spec"]["template"]["spec"]
        assert "affinity" in spec, "Must define pod anti-affinity"

    def test_has_topology_spread(self, deployment):
        spec = deployment["spec"]["template"]["spec"]
        assert "topologySpreadConstraints" in spec, "Must spread across zones"

    def test_has_prometheus_annotations(self, deployment):
        annotations = deployment["metadata"]["annotations"]
        assert annotations.get("prometheus.io/scrape") == "true"

    def test_has_circuit_breaker_config(self, deployment):
        container = deployment["spec"]["template"]["spec"]["containers"][0]
        env_names = [e["name"] for e in container.get("env", [])]
        assert "CIRCUIT_BREAKER_THRESHOLD" in env_names

    def test_graceful_termination(self, deployment):
        spec = deployment["spec"]["template"]["spec"]
        assert spec.get("terminationGracePeriodSeconds", 30) >= 30


class TestPaymentDeployment:
    """Tests for payment service deployment."""

    @pytest.fixture
    def deployment(self):
        return load_single_yaml("commerce/payment-deployment.yaml")

    def test_has_replicas(self, deployment):
        assert deployment["spec"]["replicas"] >= 5, "Payment must have >= 5 replicas"

    def test_has_resource_limits(self, deployment):
        container = deployment["spec"]["template"]["spec"]["containers"][0]
        assert "limits" in container["resources"]

    def test_has_health_checks(self, deployment):
        container = deployment["spec"]["template"]["spec"]["containers"][0]
        assert "readinessProbe" in container
        assert "livenessProbe" in container

    def test_zero_unavailable_rollout(self, deployment):
        strategy = deployment["spec"]["strategy"]
        assert strategy["rollingUpdate"]["maxUnavailable"] == 0

    def test_has_required_anti_affinity(self, deployment):
        spec = deployment["spec"]["template"]["spec"]
        anti_affinity = spec["affinity"]["podAntiAffinity"]
        assert "requiredDuringSchedulingIgnoredDuringExecution" in anti_affinity

    def test_revenue_criticality_label(self, deployment):
        labels = deployment["metadata"]["labels"]
        assert labels.get("criticality") == "revenue"

    def test_has_bulkhead_config(self, deployment):
        container = deployment["spec"]["template"]["spec"]["containers"][0]
        env_names = [e["name"] for e in container.get("env", [])]
        assert "BULKHEAD_MAX_CONCURRENT" in env_names


class TestHPA:
    """Tests for Horizontal Pod Autoscalers."""

    @pytest.fixture
    def hpas(self):
        return load_yaml("autoscaling/hpa.yaml")

    def test_checkout_hpa_exists(self, hpas):
        names = [h["metadata"]["name"] for h in hpas if h]
        assert "checkout-hpa" in names

    def test_payment_hpa_exists(self, hpas):
        names = [h["metadata"]["name"] for h in hpas if h]
        assert "payment-hpa" in names

    def test_catalog_hpa_exists(self, hpas):
        names = [h["metadata"]["name"] for h in hpas if h]
        assert "catalog-hpa" in names

    def test_hpa_has_scale_down_stabilization(self, hpas):
        for hpa in hpas:
            if not hpa:
                continue
            behavior = hpa["spec"].get("behavior", {})
            scale_down = behavior.get("scaleDown", {})
            assert scale_down.get("stabilizationWindowSeconds", 0) >= 120, \
                f"HPA {hpa['metadata']['name']} must have scale-down stabilization >= 120s"

    def test_checkout_hpa_min_replicas(self, hpas):
        for hpa in hpas:
            if hpa and hpa["metadata"]["name"] == "checkout-hpa":
                assert hpa["spec"]["minReplicas"] >= 5


class TestVPA:
    """Tests for Vertical Pod Autoscalers."""

    @pytest.fixture
    def vpas(self):
        return load_yaml("autoscaling/vpa.yaml")

    def test_vpas_exist(self, vpas):
        names = [v["metadata"]["name"] for v in vpas if v]
        assert len(names) >= 3, "Must have VPAs for all commerce services"

    def test_vpas_have_resource_limits(self, vpas):
        for vpa in vpas:
            if not vpa:
                continue
            policies = vpa["spec"]["resourcePolicy"]["containerPolicies"]
            for policy in policies:
                assert "minAllowed" in policy, f"VPA {vpa['metadata']['name']} must set minAllowed"
                assert "maxAllowed" in policy, f"VPA {vpa['metadata']['name']} must set maxAllowed"


class TestPDB:
    """Tests for PodDisruptionBudgets."""

    @pytest.fixture
    def pdbs(self):
        return load_yaml("autoscaling/pdb.yaml")

    def test_pdbs_exist(self, pdbs):
        names = [p["metadata"]["name"] for p in pdbs if p]
        assert "checkout-pdb" in names
        assert "payment-pdb" in names
        assert "catalog-pdb" in names

    def test_pdbs_have_availability_constraint(self, pdbs):
        for pdb in pdbs:
            if not pdb:
                continue
            spec = pdb["spec"]
            has_constraint = "minAvailable" in spec or "maxUnavailable" in spec
            assert has_constraint, f"PDB {pdb['metadata']['name']} must have availability constraint"

    def test_payment_pdb_high_availability(self, pdbs):
        for pdb in pdbs:
            if pdb and pdb["metadata"]["name"] == "payment-pdb":
                assert pdb["spec"].get("minAvailable", 0) >= 3, \
                    "Payment PDB must keep at least 3 pods available"
