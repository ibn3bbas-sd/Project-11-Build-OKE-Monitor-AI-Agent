# Build OKE Monitor AI Agent 🔍

> AI-powered monitoring agent for Oracle Kubernetes Engine (OKE) — stage environment.
> Checks pods, services, deployments, and nodes, then sends rich notifications to Microsoft Teams.

---

## 📐 Architecture

```
OKE Stage Cluster
  └── Pods / Services / Deployments / Nodes
          │
          │  (kubernetes Python SDK — in-cluster)
          ▼
  oke-monitor-agent (CronJob or Deployment inside OKE)
          │
          │  (HTTP POST — Incoming Webhook)
          ▼
  Microsoft Teams → #oke-stage-alerts channel
```

The agent runs **inside** the cluster using a read-only `ServiceAccount`, so no external kubeconfig is exposed.

---

## 🗂️ Project Structure

```
oke-monitor-agent/
├── agent/
│   ├── __init__.py
│   ├── main.py            ← entry point
│   ├── config.py          ← thresholds & env vars
│   ├── checker.py         ← pod / deploy / node / svc checks
│   └── notifier.py        ← Teams Adaptive Card sender
├── k8s/
│   ├── namespace.yaml
│   ├── rbac.yaml          ← ServiceAccount + ClusterRole (read-only)
│   ├── secret.yaml        ← Teams webhook URL
│   ├── cronjob.yaml       ← Option A: scheduled every 5 min
│   └── deployment.yaml    ← Option B: always-on loop
├── docs/
│   ├── SETUP.md           ← full setup guide
│   └── ALERTS.md          ← alert types reference
├── .github/
│   └── workflows/
│       └── build-push.yml ← CI: build & push image to OCIR
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
```

---

## ⚡ Quick Start

### 1. Clone the repo
```bash
git clone https://github.com/<your-org>/oke-monitor-agent.git
cd oke-monitor-agent
```

### 2. Set your Teams webhook
```bash
cp .env.example .env
# Edit .env and fill in TEAMS_WEBHOOK_URL
```

### 3. Build & push Docker image
```bash
docker build -t <region>.ocir.io/<tenancy>/<repo>/oke-monitor:latest .
docker push <region>.ocir.io/<tenancy>/<repo>/oke-monitor:latest
```

### 4. Deploy to OKE
```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/rbac.yaml
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/cronjob.yaml     # or deployment.yaml
```

### 5. Test immediately
```bash
kubectl create job --from=cronjob/oke-monitor manual-test -n monitoring
kubectl logs -n monitoring job/manual-test -f
```

---

## 🔔 Alert Types

| Alert | Severity | Trigger |
|---|---|---|
| Pod CrashLoopBackOff | 🔴 Critical | Container in crash loop |
| Pod OOMKilled | 🔴 Critical | Out of memory kill |
| High restart count | 🟡 Warning | Restarts ≥ 5 |
| Deployment not ready | 🔴 Critical | Ready < Desired replicas |
| Node not ready | 🔴 Critical | Node condition ≠ Ready |
| Daily health summary | 🟢 Info | Scheduled digest |

---

## ⚙️ Configuration

All config is via environment variables (stored in Kubernetes Secret):

| Variable | Default | Description |
|---|---|---|
| `TEAMS_WEBHOOK_URL` | required | Incoming Webhook URL from Teams |
| `NAMESPACE` | `default` | Kubernetes namespace to monitor (`*` = all) |
| `CHECK_INTERVAL_SECONDS` | `300` | Poll interval in always-on mode |
| `RESTART_COUNT_THRESHOLD` | `5` | Restarts before alert fires |
| `CPU_THRESHOLD_PERCENT` | `80` | CPU alert threshold |
| `MEMORY_THRESHOLD_PERCENT` | `80` | Memory alert threshold |
| `SEND_SUMMARY` | `true` | Send a health summary after each check |

---

## 🛡️ Security

- Agent uses a **read-only** `ClusterRole` — no write permissions.
- Teams webhook stored as a **Kubernetes Secret**, never in the image.
- Image built from `python:3.11-slim` — minimal attack surface.

---

## 🚀 CI/CD

GitHub Actions workflow (`.github/workflows/build-push.yml`) automatically:
1. Builds the Docker image on every push to `main`.
2. Pushes to OCI Container Registry (OCIR).
3. (Optional) Triggers a rolling restart of the in-cluster deployment.

Required GitHub Secrets:
- `OCIR_USERNAME`
- `OCIR_TOKEN`
- `OCIR_REGISTRY` (e.g. `ap-tokyo-1.ocir.io`)
- `OCIR_REPO` (e.g. `mytenancy/myrepo/oke-monitor`)

---

## 📄 License

MIT
