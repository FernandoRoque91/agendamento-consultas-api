#!/usr/bin/env bash
# Retorna para a versão anterior (ou para uma tag informada).
# Uso:  ./scripts/rollback.sh            -> volta para a versão anterior registrada
#       ./scripts/rollback.sh 1.0.0      -> volta para a tag informada
set -euo pipefail

cd "$(dirname "$0")/.."

ALVO="${1:-$(cat .deploy/previous_tag 2>/dev/null || true)}"
if [[ -z "$ALVO" ]]; then
  echo "Nenhuma versão anterior registrada em .deploy/previous_tag. Informe a tag: $0 <tag>" >&2
  exit 1
fi

echo "==> Rollback para a versão $ALVO"
bash scripts/deploy.sh "$ALVO"
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) rollback $ALVO" >> .deploy/history.log
