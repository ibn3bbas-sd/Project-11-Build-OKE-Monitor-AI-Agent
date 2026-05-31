"""
main.py — Entry point for the OKE Monitor Agent.

Modes:
  - CronJob mode (default): runs once, sends alerts, exits.
    Used by k8s/cronjob.yaml (scheduled every 5 min by Kubernetes).

  - Always-on mode: set env var ALWAYS_ON=true.
    Loops with sleep. Used by k8s/deployment.yaml.
"""

import logging
import os
import time

from kubernetes import client, config as k8s_config

from agent import config
from agent.checker import run_full_check
from agent.notifier import send_summary

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

ALWAYS_ON: bool = os.getenv("ALWAYS_ON", "false").lower() == "true"


def load_kube() -> None:
    """Load kubeconfig — in-cluster first, fallback to local for dev."""
    try:
        k8s_config.load_incluster_config()
        log.info("Loaded in-cluster kubeconfig.")
    except k8s_config.ConfigException:
        k8s_config.load_kube_config()
        log.info("Loaded local kubeconfig (dev mode).")


def run_once() -> None:
    v1      = client.CoreV1Api()
    apps_v1 = client.AppsV1Api()

    log.info("Starting cluster check — namespace: %s", config.NAMESPACE)
    report = run_full_check(v1, apps_v1)

    log.info(
        "Check complete. Pods ok=%d bad=%d | Deployments ok=%d bad=%d | "
        "Nodes ok=%d bad=%d | Services=%d",
        report.pods.ok, report.pods.bad,
        report.deployments.ok, report.deployments.bad,
        report.nodes.ok, report.nodes.bad,
        report.services_total,
    )

    if config.SEND_SUMMARY:
        send_summary(
            namespace=report.namespace,
            pods_ok=report.pods.ok,
            pods_bad=report.pods.bad,
            deployments_ok=report.deployments.ok,
            deployments_bad=report.deployments.bad,
            services_total=report.services_total,
            nodes_ok=report.nodes.ok,
            nodes_bad=report.nodes.bad,
        )
        log.info("Summary sent to Teams.")


def main() -> None:
    load_kube()

    if ALWAYS_ON:
        log.info("Running in always-on mode. Interval: %ds", config.CHECK_INTERVAL_SECONDS)
        while True:
            try:
                run_once()
            except Exception as exc:
                log.error("Check failed: %s", exc, exc_info=True)
            time.sleep(config.CHECK_INTERVAL_SECONDS)
    else:
        log.info("Running in single-shot mode (CronJob).")
        run_once()


if __name__ == "__main__":
    main()
