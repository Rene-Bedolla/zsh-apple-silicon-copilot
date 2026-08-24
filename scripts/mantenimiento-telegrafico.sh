#!/usr/bin/env zsh
# -------------------------------------------------------------------
# mantenimiento-telegrafico
# Descripción: Resume el último mantenimiento y deja el hook listo para Telegram.
# Uso: mantenimiento-telegrafico [brew|optimize|clean|full]
# -------------------------------------------------------------------
set -euo pipefail

modo="${1:-full}"
log_dir="$HOME/Library/Logs/mantenimiento-mac"
ultimo_resumen=$(ls -t "$log_dir/${modo}-"*.resumen.txt 2>/dev/null | head -1 || true)

if [[ -z "$ultimo_resumen" ]]; then
  echo "No hay resumen para $modo"
  exit 0
fi

echo "--- RESUMEN $modo ---"
cat "$ultimo_resumen"

echo "--- FIN ---"
