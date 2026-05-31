"""
notifier.py — Sends Adaptive Cards to Microsoft Teams via Incoming Webhook.
"""

import requests
from dataclasses import dataclass
from agent.config import TEAMS_WEBHOOK_URL


# ── Data model ─────────────────────────────────────────────────────────────

@dataclass
class Fact:
    title: str
    value: str


@dataclass
class Alert:
    title: str
    color: str          # "attention" | "warning" | "good" | "accent"
    facts: list[Fact]
    description: str = ""


# ── Internal helpers ───────────────────────────────────────────────────────

def _build_card(alert: Alert) -> dict:
    body = [
        {
            "type": "TextBlock",
            "text": alert.title,
            "weight": "Bolder",
            "size": "Medium",
            "color": alert.color,
            "wrap": True,
        }
    ]

    if alert.description:
        body.append({
            "type": "TextBlock",
            "text": alert.description,
            "isSubtle": True,
            "wrap": True,
        })

    if alert.facts:
        body.append({
            "type": "FactSet",
            "facts": [{"title": f.title, "value": f.value} for f in alert.facts],
        })

    return {
        "type": "message",
        "attachments": [
            {
                "contentType": "application/vnd.microsoft.card.adaptive",
                "content": {
                    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                    "type": "AdaptiveCard",
                    "version": "1.4",
                    "body": body,
                },
            }
        ],
    }


def _post(card: dict) -> None:
    resp = requests.post(TEAMS_WEBHOOK_URL, json=card, timeout=10)
    resp.raise_for_status()


# ── Public API ─────────────────────────────────────────────────────────────

def send_alert(alert: Alert) -> None:
    """Send a single alert card to Teams."""
    _post(_build_card(alert))


def send_pod_crash(namespace: str, pod: str, reason: str, restarts: int) -> None:
    send_alert(Alert(
        title=f"🔴 Pod issue — {pod}",
        color="attention",
        description="A container is in a failed state and may need attention.",
        facts=[
            Fact("Namespace", namespace),
            Fact("Pod", pod),
            Fact("Reason", reason),
            Fact("Restarts", str(restarts)),
        ],
    ))


def send_high_restarts(namespace: str, pod: str, restarts: int) -> None:
    send_alert(Alert(
        title=f"🟡 High restarts — {pod}",
        color="warning",
        facts=[
            Fact("Namespace", namespace),
            Fact("Pod", pod),
            Fact("Restart count", str(restarts)),
        ],
    ))


def send_deployment_not_ready(namespace: str, name: str, desired: int, ready: int) -> None:
    send_alert(Alert(
        title=f"🔴 Deployment not ready — {name}",
        color="attention",
        facts=[
            Fact("Namespace", namespace),
            Fact("Deployment", name),
            Fact("Desired replicas", str(desired)),
            Fact("Ready replicas", str(ready)),
        ],
    ))


def send_node_not_ready(node: str, status: str, reason: str) -> None:
    send_alert(Alert(
        title=f"🔴 Node not ready — {node}",
        color="attention",
        facts=[
            Fact("Node", node),
            Fact("Status", status),
            Fact("Reason", reason),
        ],
    ))


def send_summary(
    namespace: str,
    pods_ok: int,
    pods_bad: int,
    deployments_ok: int,
    deployments_bad: int,
    services_total: int,
    nodes_ok: int,
    nodes_bad: int,
) -> None:
    overall_ok = not pods_bad and not deployments_bad and not nodes_bad
    send_alert(Alert(
        title="📊 OKE Stage — Health Summary",
        color="good" if overall_ok else "attention",
        description="Periodic cluster health digest.",
        facts=[
            Fact("Namespace", namespace),
            Fact("Pods healthy / total", f"{pods_ok} / {pods_ok + pods_bad}"),
            Fact("Pods with issues", str(pods_bad)),
            Fact("Deployments ready / total", f"{deployments_ok} / {deployments_ok + deployments_bad}"),
            Fact("Deployments not ready", str(deployments_bad)),
            Fact("Services", str(services_total)),
            Fact("Nodes ready / total", f"{nodes_ok} / {nodes_ok + nodes_bad}"),
        ],
    ))
