# Alert Types Reference

All alerts are sent as Microsoft Teams Adaptive Cards.

---

## 🔴 Critical alerts

### Pod CrashLoopBackOff
Container is restarting in a crash loop. Usually caused by application errors, misconfiguration, or missing environment variables.

**Triggered by**: `waiting.reason == "CrashLoopBackOff"`

### Pod OOMKilled
Container was killed by the OS because it exceeded its memory limit.

**Triggered by**: `waiting.reason == "OOMKilled"`

**Fix**: Increase `resources.limits.memory` in the pod spec.

### Pod ImagePullBackOff / ErrImagePull
Kubernetes cannot pull the container image. Usually an OCIR auth issue or wrong image name.

**Triggered by**: `waiting.reason in ["ImagePullBackOff", "ErrImagePull"]`

### Deployment not ready
One or more replicas are unavailable.

**Triggered by**: `ready_replicas < desired_replicas`

### Node not ready
A cluster node has left the Ready state. This is a serious infrastructure issue.

**Triggered by**: `node.status.conditions[type=Ready].status != "True"`

---

## 🟡 Warning alerts

### High restart count
A container has restarted more than `RESTART_COUNT_THRESHOLD` (default: 5) times.
Not yet in CrashLoopBackOff but trending in that direction.

**Triggered by**: `restart_count >= RESTART_COUNT_THRESHOLD`

---

## 🟢 Info / summary

### Health summary
Sent after every check cycle. Shows an overview of pods, deployments, services, and nodes.
Color is **green** if everything is healthy, **red** if any issues were found.

**Triggered by**: every run (can be disabled with `SEND_SUMMARY=false`)

---

## Alert card anatomy

Each Teams card contains:

- **Title** — alert type and resource name
- **Description** — brief explanation (on critical alerts)
- **Fact set** — namespace, resource name, specific details

---

## Silencing alerts

To temporarily silence alerts during planned maintenance:
1. Scale the CronJob down: `kubectl patch cronjob oke-monitor -n monitoring -p '{"spec":{"suspend":true}}'`
2. Resume: `kubectl patch cronjob oke-monitor -n monitoring -p '{"spec":{"suspend":false}}'`
