#!/usr/bin/env bash
# Розгортання застосунку Student Deadlines у локальному кластері Kubernetes (kind).
# Використання: ./k8s-deploy.sh [up|down]
set -euo pipefail
cd "$(dirname "$0")"

CLUSTER=devops
IMAGE=deadlines-api:1.0
INGRESS_URL=https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.12.1/deploy/static/provider/kind/deploy.yaml
METRICS_URL=https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml

need() { command -v "$1" >/dev/null 2>&1 || { echo "ERROR: '$1' не знайдено"; exit 1; }; }

up() {
  need docker; need kind; need kubectl
  if ! kind get clusters | grep -qx "$CLUSTER"; then
    echo ">> створюємо кластер kind '$CLUSTER'"
    kind create cluster --config kind-config.yaml --wait 120s
  fi
  kubectl config use-context "kind-$CLUSTER" >/dev/null

  echo ">> збираємо образ і завантажуємо його у вузол кластера"
  docker build -t "$IMAGE" ../lr1
  kind load docker-image "$IMAGE" --name "$CLUSTER"

  echo ">> Ingress-контролер NGINX"
  kubectl apply -f "$INGRESS_URL"
  kubectl -n ingress-nginx rollout status deploy/ingress-nginx-controller --timeout=180s

  echo ">> metrics-server (для kubectl top)"
  kubectl apply -f "$METRICS_URL"
  kubectl -n kube-system patch deploy metrics-server --type=json \
    -p '[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--kubelet-insecure-tls"}]' || true

  echo ">> застосовуємо маніфести"
  kubectl apply -f k8s/00-namespace.yaml
  kubectl apply -f k8s/
  kubectl -n deadlines rollout status deploy/postgres --timeout=180s
  kubectl -n deadlines rollout status deploy/api --timeout=180s
  kubectl -n deadlines rollout status deploy/producer --timeout=120s
  kubectl -n deadlines rollout status deploy/consumer --timeout=120s
  kubectl -n deadlines wait --for=condition=Ready pod/log-sidecar --timeout=120s

  echo ">> смоук-тест через NodePort (localhost:30080) та Ingress (localhost:8081)"
  for i in $(seq 1 20); do curl -fs localhost:30080/health >/dev/null && break; sleep 3; done
  curl -s -X POST localhost:30080/deadlines -H 'Content-Type: application/json' \
       -d '{"subject":"DevOps","title":"Практичний проект 2","due":"2026-12-21"}'; echo
  for i in $(seq 1 30); do curl -fs -H 'Host: deadlines.localtest.me' localhost:8081/deadlines && break; sleep 4; done; echo
}

down() { kind delete cluster --name "$CLUSTER"; }

case "${1:-up}" in
  up) up ;;
  down) down ;;
  *) echo "Використання: $0 [up|down]"; exit 2 ;;
esac
