# AI Incident Prevention System in DevOps

This project includes:
- a notebook MVP for exploration (`ai_incident_prevention_mvp.ipynb`)
- a production-ready API service for CI/CD risk gating (`app/`)
- training, scoring, model lifecycle, and rollback automation (`scripts/`)
- Kubernetes deployment assets and CI workflows (`k8s/`, `.github/workflows/`)

## Project Structure

- `ai_incident_prevention_mvp.ipynb`: exploratory notebook and demo
- `src/ai_incident_prevention/`: reusable package modules
- `app/api.py`: FastAPI service exposing `/score`, `/score/batch`, `/healthz`, `/readyz`, `/metrics`
- `scripts/train_model.py`: train + register model version
- `scripts/retrain_and_promote.py`: gated retraining + promotion
- `scripts/rollback_model.py`: rollback to previous model version
- `scripts/cicd_gate_check.py`: CI/CD deployment gate client
- `k8s/`: namespace, RBAC, deployment, service, HPA, network policy, monitoring
- `registry/`: version registry and active model pointer
- `docs/OPERATIONS.md`: reliability/security/monitoring runbook

## Install

```bash
pip install -r requirements.txt
```

## Local Run (API + Model)

### 1) Train and register a model

```bash
python scripts/train_model.py
```

Outputs:
- `models/incident_model.joblib`
- `models/model_metrics.json`
- `models/feature_importance.csv`
- `registry/versions/<version>.json`
- `registry/current.json`

Use your own data:

```bash
python scripts/train_model.py --train-data path/to/training_data.csv
```

Your training CSV must include all feature columns plus:
- `incident_next_hour` (0/1 label)

### 2) Start API service

```bash
python -m uvicorn app.api:app --host 0.0.0.0 --port 8080
```

### 3) Score via API

```bash
curl -X POST "http://127.0.0.1:8080/score" \
  -H "Content-Type: application/json" \
  -d @data/cicd_payload_sample.json
```

### 4) CLI scoring (optional)

```bash
python scripts/score_live_signals.py --input-data data/live_signals_sample.csv --output-path data/live_scored_output.csv
```

## CI/CD Risk Gate

Call the deployment gate from your pipeline:

```bash
python scripts/cicd_gate_check.py \
  --api-url http://127.0.0.1:8080/score \
  --payload-file data/cicd_payload_sample.json \
  --audit-output logs/cicd_gate_decision.json \
  --fail-open
```

Exit codes:
- `0`: proceed
- `2`: block deployment
- `3`: manual approval required

## Kubernetes Deployment

Apply manifests (after replacing image and secret values):

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/serviceaccount.yaml
kubectl apply -f k8s/rbac.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secret.example.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/hpa.yaml
kubectl apply -f k8s/networkpolicy.yaml
```

## Model Lifecycle

Run retrain + promote gate:

```bash
python scripts/retrain_and_promote.py --registry-dir registry --min-auc-absolute 0.60 --min-auc-improvement 0.00
```

Rollback active model:

```bash
python scripts/rollback_model.py --registry-dir registry
```

## Testing

```bash
python -m pytest -q
```

## Notebook Usage

Start notebook mode if you want charts and interactive analysis:

```bash
jupyter notebook
```
