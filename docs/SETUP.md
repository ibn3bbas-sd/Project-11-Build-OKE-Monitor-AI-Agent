# Setup Guide

Complete walkthrough for deploying the OKE Monitor Agent to your stage cluster.

---

## Prerequisites

| Tool | Version | Purpose |
|---|---|---|
| `kubectl` | 1.27+ | Manage the OKE cluster |
| `docker` | 24+ | Build the agent image |
| Python | 3.11+ | Local development only |
| OCI CLI | latest | Push images to OCIR |

---

## Step 1 — Create the Teams Incoming Webhook

1. Open Microsoft Teams.
2. Go to your monitoring channel (create one if needed, e.g. `#oke-stage-alerts`).
3. Click **⋯ More options → Manage channel → Connectors**.
4. Search for **Incoming Webhook** → click **Configure**.
5. Name it `OKE Stage Monitor`, upload an icon (optional), click **Create**.
6. **Copy the webhook URL** — you will need it in Step 3.

---

## Step 2 — Configure OCI Container Registry (OCIR)

```bash
# Log in to OCIR (replace values with your tenancy details)
docker login <region>.ocir.io \
  -u '<tenancy-namespace>/<oci-username>' \
  -p '<auth-token>'
```

> Generate an Auth Token in OCI Console → Identity → Users → your user → Auth Tokens.

---

## Step 3 — Configure the secret

```bash
# Copy the template and fill in your values
cp k8s/secret.yaml k8s/secret.local.yaml

# Edit k8s/secret.local.yaml — replace REPLACE_ME with your webhook URL
# Also set NAMESPACE to the namespace you want to monitor
```

---

## Step 4 — Build and push the image

```bash
export OCIR_REGISTRY="<region>.ocir.io"
export OCIR_REPO="<tenancy>/<repo>"

docker build -t $OCIR_REGISTRY/$OCIR_REPO/oke-monitor:latest .
docker push $OCIR_REGISTRY/$OCIR_REPO/oke-monitor:latest
```

Then update `k8s/cronjob.yaml` (or `deployment.yaml`) — replace the `image:` placeholder with your image path.

---

## Step 5 — Deploy to OKE

```bash
# Create the monitoring namespace
kubectl apply -f k8s/namespace.yaml

# Apply RBAC (ServiceAccount + ClusterRole)
kubectl apply -f k8s/rbac.yaml

# Apply the secret (use your local copy, not the template)
kubectl apply -f k8s/secret.local.yaml

# Deploy as a CronJob (Option A — recommended)
kubectl apply -f k8s/cronjob.yaml

# OR as an always-on Deployment (Option B)
# kubectl apply -f k8s/deployment.yaml
```

---

## Step 6 — Verify deployment

```bash
# Check the CronJob was created
kubectl get cronjob -n monitoring

# Manually trigger a run right now (don't wait 5 min)
kubectl create job --from=cronjob/oke-monitor test-run -n monitoring

# Watch the logs
kubectl logs -n monitoring job/test-run -f
```

You should see a health summary card appear in your Teams channel within ~10 seconds.

---

## Step 7 — Set up GitHub Actions (CI/CD)

Add the following secrets to your GitHub repository (Settings → Secrets → Actions):

| Secret | Value |
|---|---|
| `OCIR_REGISTRY` | e.g. `ap-tokyo-1.ocir.io` |
| `OCIR_USERNAME` | `<tenancy-namespace>/<oci-username>` |
| `OCIR_TOKEN` | your OCI Auth Token |
| `OCIR_REPO` | e.g. `mytenancy/myrepo` |

After that, every push to `main` automatically builds and pushes a new image.

---

## Local development

```bash
# Install dependencies
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Copy and fill in .env
cp .env.example .env

# Run locally (uses your local kubeconfig)
python -m agent.main
```

---

## Troubleshooting

**No messages in Teams**
- Check the webhook URL in the secret is correct.
- Check pod logs: `kubectl logs -n monitoring job/<job-name> -f`

**ImagePullBackOff on the pod**
- The cluster cannot pull from OCIR. Add an `imagePullSecret` referencing your OCIR credentials.
- See [OCI docs on OCIR pull secrets](https://docs.oracle.com/en-us/iaas/Content/Registry/Tasks/registrypullingimagesfromocir.htm).

**RBAC permission denied errors**
- Re-apply `k8s/rbac.yaml` and confirm the `ServiceAccount` name matches the `CronJob`.

**CronJob not firing**
- Check cluster time zone: `kubectl get nodes -o wide`
- Verify with `kubectl describe cronjob oke-monitor -n monitoring`
