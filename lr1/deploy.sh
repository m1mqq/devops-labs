#!/usr/bin/env bash
# Розгортання багатоконтейнерного застосунку Student Deadlines API.
# Використання: ./deploy.sh [up|down|reset|status]
set -euo pipefail
cd "$(dirname "$0")"

DOCKER="${DOCKER:-docker}"
API="http://localhost:8000"

need() { command -v "$1" >/dev/null 2>&1 || { echo "ERROR: '$1' не знайдено"; exit 1; }; }

wait_for_api() {
  echo -n "Очікуємо готовність API"
  for _ in $(seq 1 40); do
    if curl -fs "$API/health" >/dev/null 2>&1; then echo " - OK"; return 0; fi
    echo -n "."; sleep 2
  done
  echo; echo "ERROR: API не відповідає"; $DOCKER compose logs --tail 30 api; exit 1
}

case "${1:-up}" in
  up)
    need "$DOCKER"; need curl
    $DOCKER compose up -d --build
    wait_for_api
    echo "--- Смоук-тест ---"
    curl -s -X POST "$API/deadlines" -H 'Content-Type: application/json' \
         -d '{"subject":"DevOps","title":"Практичний проект 1","due":"2026-12-21"}'; echo
    curl -s "$API/deadlines"; echo
    $DOCKER compose ps
    echo "API: $API   pgAdmin: http://localhost:5050"
    ;;
  down)   $DOCKER compose down ;;                 # volume зберігається
  reset)  $DOCKER compose down -v ;;              # разом із volume
  status) $DOCKER compose ps ;;
  *) echo "Використання: $0 [up|down|reset|status]"; exit 2 ;;
esac
