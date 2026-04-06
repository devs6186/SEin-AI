# Deployment Guide (Kubernetes + CI/CD)

## 1) Build and push image

```bash
docker build -t ghcr.io/your-org/ai-incident-risk-gate:<tag> .
docker push ghcr.io/your-org/ai-incident-risk-gate:<tag>
```

Update image in `k8s/deployment.yaml`.

## 2) Configure secrets

Create production secret from secure values (never commit plaintext):

```bash
kubectl -n ai-incident-risk-gate create secret generic risk-gate-secrets \
  --from-literal=SLACK_WEBHOOK_URL='...' \
  --from-literal=PAGERDUTY_ROUTING_KEY='...'
```

## 3) Deploy to cluster

```bash
kubectl apply -k k8s
kubectl -n ai-incident-risk-gate rollout status deploy/ai-incident-risk-gate
```

## 4) Validate runtime

```bash
kubectl -n ai-incident-risk-gate port-forward svc/ai-incident-risk-gate 8080:80
curl http://127.0.0.1:8080/healthz
curl http://127.0.0.1:8080/readyz
```

## 5) Enable gate in CI/CD

Use `.github/workflows/risk-gate.yml` pattern or equivalent pipeline stage:
- gather deployment feature payload
- call `/score`
- enforce:
  - `proceed` -> continue
  - `manual_approval` -> wait for approval
  - `block` -> fail deployment

## 6) Rollback procedure

```bash
python scripts/rollback_model.py --registry-dir registry
kubectl -n ai-incident-risk-gate rollout restart deploy/ai-incident-risk-gate
```

## 7) Promotion policy

Use scheduled workflow `.github/workflows/model-lifecycle.yml`:
- retrain candidate model
- compare candidate vs active quality thresholds
- promote only if quality gates pass
