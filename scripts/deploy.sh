#!/usr/bin/env bash
# Implanta uma versão específica da imagem usando Docker Compose.
# Uso:  ./scripts/deploy.sh <tag>      ex.: ./scripts/deploy.sh 1.2.0
#
# - Lê API_IMAGE do ambiente ou do arquivo .env
# - Guarda a versão anterior em .deploy/ para permitir rollback
# - Se a nova versão não ficar saudável, faz rollback automático
#
# Variáveis opcionais: SKIP_PULL=1 (usar imagem local), API_PORT (padrão 8000)
set -euo pipefail

cd "$(dirname "$0")/.."

TAG="${1:?Uso: $0 <tag da imagem>}"
PORT="${API_PORT:-8000}"
STATE_DIR=".deploy"
mkdir -p "$STATE_DIR"

ATUAL="$(cat "$STATE_DIR/current_tag" 2>/dev/null || true)"

aguardar_saude() {
  for _ in $(seq 1 30); do
    if curl -fsS "http://localhost:${PORT}/health/ready" >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  return 1
}

subir() {
  export API_TAG="$1"
  if [[ "${SKIP_PULL:-0}" != "1" ]]; then
    docker compose pull api
  fi
  docker compose up -d --no-build api
}

echo "==> Implantando versão: $TAG (versão atual: ${ATUAL:-nenhuma})"
subir "$TAG"

if aguardar_saude; then
  [[ -n "$ATUAL" && "$ATUAL" != "$TAG" ]] && echo "$ATUAL" > "$STATE_DIR/previous_tag"
  echo "$TAG" > "$STATE_DIR/current_tag"
  echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) deploy $TAG" >> "$STATE_DIR/history.log"
  echo "==> Deploy concluído: $(curl -fsS "http://localhost:${PORT}/health")"
else
  echo "!!  Versão $TAG não ficou saudável. Logs:" >&2
  docker compose logs --tail=50 api >&2 || true
  if [[ -n "$ATUAL" ]]; then
    echo "==> Rollback automático para $ATUAL" >&2
    subir "$ATUAL"
    aguardar_saude && echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) rollback-auto $ATUAL (falha em $TAG)" >> "$STATE_DIR/history.log"
  fi
  exit 1
fi
