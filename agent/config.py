"""
config.py — All configuration loaded from environment variables.
Set these via Kubernetes Secret (see k8s/secret.yaml).
"""

import os


# ── Teams ──────────────────────────────────────────────────────────────────
TEAMS_WEBHOOK_URL: str = os.environ["TEAMS_WEBHOOK_URL"]

# ── Kubernetes ─────────────────────────────────────────────────────────────
NAMESPACE: str = os.getenv("NAMESPACE", "default")          # "*" = all namespaces

# ── Scheduling (always-on mode only) ───────────────────────────────────────
CHECK_INTERVAL_SECONDS: int = int(os.getenv("CHECK_INTERVAL_SECONDS", "300"))

# ── Alert thresholds ───────────────────────────────────────────────────────
RESTART_COUNT_THRESHOLD: int = int(os.getenv("RESTART_COUNT_THRESHOLD", "5"))
CPU_THRESHOLD_PERCENT: int   = int(os.getenv("CPU_THRESHOLD_PERCENT", "80"))
MEMORY_THRESHOLD_PERCENT: int = int(os.getenv("MEMORY_THRESHOLD_PERCENT", "80"))

# ── Features ───────────────────────────────────────────────────────────────
SEND_SUMMARY: bool = os.getenv("SEND_SUMMARY", "true").lower() == "true"

# ── Pod failure reasons that trigger a critical alert ──────────────────────
CRITICAL_WAITING_REASONS: tuple[str, ...] = (
    "CrashLoopBackOff",
    "OOMKilled",
    "Error",
    "CreateContainerConfigError",
    "ImagePullBackOff",
    "ErrImagePull",
)
