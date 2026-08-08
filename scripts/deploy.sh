#!/usr/bin/env bash
# Blue-green style rollout helper.
set -euo pipefail
TAG="${1:?usage: deploy.sh <image-tag>}"
kubectl apply -k kubernetes/
kubectl -n platform set image deployment/platform-web "web=ghcr.io/your-org/enterprise-platform:${TAG}"
kubectl -n platform rollout status deployment/platform-web --timeout=180s || {
  echo "rollout failed, rolling back"; kubectl -n platform rollout undo deployment/platform-web; exit 1; }
