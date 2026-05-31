"""
checker.py — Kubernetes health checks for pods, deployments, nodes, and services.
Returns structured results and fires Teams alerts on issues found.
"""

from dataclasses import dataclass, field
from kubernetes import client
from agent import config, notifier


# ── Result models ──────────────────────────────────────────────────────────

@dataclass
class PodResult:
    ok: int = 0
    bad: int = 0
    issues: list[str] = field(default_factory=list)


@dataclass
class DeploymentResult:
    ok: int = 0
    bad: int = 0
    issues: list[str] = field(default_factory=list)


@dataclass
class NodeResult:
    ok: int = 0
    bad: int = 0
    issues: list[str] = field(default_factory=list)


@dataclass
class ClusterReport:
    namespace: str
    pods: PodResult
    deployments: DeploymentResult
    nodes: NodeResult
    services_total: int


# ── Pod checks ─────────────────────────────────────────────────────────────

def check_pods(v1: client.CoreV1Api, namespace: str) -> PodResult:
    result = PodResult()

    if namespace == "*":
        pods = v1.list_pod_for_all_namespaces().items
    else:
        pods = v1.list_namespaced_pod(namespace).items

    for pod in pods:
        ns   = pod.metadata.namespace
        name = pod.metadata.name
        has_issue = False

        for cs in (pod.status.container_statuses or []):
            restarts = cs.restart_count
            waiting  = cs.state.waiting

            if waiting and waiting.reason in config.CRITICAL_WAITING_REASONS:
                has_issue = True
                result.issues.append(f"{ns}/{name}: {waiting.reason}")
                notifier.send_pod_crash(ns, name, waiting.reason, restarts)

            elif restarts >= config.RESTART_COUNT_THRESHOLD:
                has_issue = True
                result.issues.append(f"{ns}/{name}: {restarts} restarts")
                notifier.send_high_restarts(ns, name, restarts)

        if has_issue:
            result.bad += 1
        else:
            result.ok += 1

    return result


# ── Deployment checks ──────────────────────────────────────────────────────

def check_deployments(apps_v1: client.AppsV1Api, namespace: str) -> DeploymentResult:
    result = DeploymentResult()

    if namespace == "*":
        deploys = apps_v1.list_deployment_for_all_namespaces().items
    else:
        deploys = apps_v1.list_namespaced_deployment(namespace).items

    for d in deploys:
        ns      = d.metadata.namespace
        name    = d.metadata.name
        desired = d.spec.replicas or 1
        ready   = d.status.ready_replicas or 0

        if ready < desired:
            result.bad += 1
            result.issues.append(f"{ns}/{name}: {ready}/{desired} ready")
            notifier.send_deployment_not_ready(ns, name, desired, ready)
        else:
            result.ok += 1

    return result


# ── Node checks ────────────────────────────────────────────────────────────

def check_nodes(v1: client.CoreV1Api) -> NodeResult:
    result = NodeResult()

    for node in v1.list_node().items:
        name      = node.metadata.name
        has_issue = False

        for cond in node.status.conditions:
            if cond.type == "Ready" and cond.status != "True":
                has_issue = True
                result.issues.append(f"{name}: {cond.reason}")
                notifier.send_node_not_ready(name, cond.status, cond.reason or "unknown")

        if has_issue:
            result.bad += 1
        else:
            result.ok += 1

    return result


# ── Services ───────────────────────────────────────────────────────────────

def count_services(v1: client.CoreV1Api, namespace: str) -> int:
    if namespace == "*":
        return len(v1.list_service_for_all_namespaces().items)
    return len(v1.list_namespaced_service(namespace).items)


# ── Full cluster check ─────────────────────────────────────────────────────

def run_full_check(v1: client.CoreV1Api, apps_v1: client.AppsV1Api) -> ClusterReport:
    ns = config.NAMESPACE
    return ClusterReport(
        namespace=ns,
        pods=check_pods(v1, ns),
        deployments=check_deployments(apps_v1, ns),
        nodes=check_nodes(v1),
        services_total=count_services(v1, ns),
    )
