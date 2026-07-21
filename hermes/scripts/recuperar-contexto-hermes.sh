#!/usr/bin/env zsh
set -uo pipefail

HERMESDIR="$HOME/Documents/dotfiles/hermes"
HERMESHOME="$HOME/.hermes"
SALIDADIR="$HERMESDIR/resumenes"
FECHA=$(date +%Y%m%d-%H%M%S)
SALIDA="$SALIDADIR/contexto-hermes-$FECHA.txt"

mkdir -p "$SALIDADIR"

seccion() {
  echo ""
  echo "================================================================"
  echo "## $1"
  echo "================================================================"
}

volcar_archivo() {
  local ruta="$1"
  local max_lines="${2:-0}"
  if [[ -f "$ruta" ]]; then
    echo "--- ARCHIVO: $ruta ---"
    if [[ "$max_lines" -gt 0 ]]; then
      tail -n "$max_lines" "$ruta"
    else
      cat "$ruta"
    fi
    echo "--- FIN: $ruta ---"
  else
    echo "[AUSENTE] $ruta"
  fi
}

resumen_archivos() {
  local dir="$1"
  local max_depth="${2:-3}"
  if [[ -d "$dir" ]]; then
    find "$dir" -maxdepth "$max_depth" -type f \
      ! -path '*/.git/*' \
      ! -path '*/chromadb/*' \
      ! -path '*/__pycache__/*' \
      ! -path '*/sessions/*' \
      ! -path '*/session*' \
      ! -path '*/request_dump*' \
      ! -path '*/bootstrap-cache/*' \
      ! -path '*/cache/*' \
      ! -path '*/hermes-agent/*' \
      ! -name '*.bak-*' \
      ! -name '*.zip' \
      ! -name '*.png' \
      ! -name '*.jpg' \
      ! -name '*.jpeg' \
      ! -name '*.mp4' \
      ! -name '*.mov' \
      ! -name '*.wav' \
      ! -name '*.m4a' \
      ! -name '*.db' \
      ! -name '*.sqlite*' \
      ! -name '*.log' \
      ! -name '*.jsonl' \
      | sort
  else
    echo "[AUSENTE] $dir"
  fi
}

listar_grande() {
  local dir="$1"
  local limit="${2:-8}"
  if [[ -d "$dir" ]]; then
    find "$dir" -type f \
      ! -path '*/.git/*' \
      ! -path '*/chromadb/*' \
      ! -path '*/__pycache__/*' \
      ! -path '*/sessions/*' \
      ! -path '*/session*' \
      ! -path '*/request_dump*' \
      ! -path '*/bootstrap-cache/*' \
      ! -path '*/cache/*' \
      ! -path '*/hermes-agent/*' \
      ! -name '*.bak-*' \
      ! -name '*.zip' \
      ! -name '*.png' \
      ! -name '*.jpg' \
      ! -name '*.jpeg' \
      ! -name '*.mp4' \
      ! -name '*.mov' \
      ! -name '*.wav' \
      ! -name '*.m4a' \
      ! -name '*.db' \
      ! -name '*.sqlite*' \
      ! -name '*.log' \
      ! -name '*.jsonl' \
      -exec du -k {} + 2>/dev/null \
      | sort -nr \
      | head -n "$limit" \
      | awk '{printf "%8s KB  %s\n", $1, $2}'
  else
    echo "[AUSENTE] $dir"
  fi
}

{
  echo "CONTEXTO HERMES CONSOLIDADO"
  echo "Generado: $(date '+%Y-%m-%d %H:%M:%S')"
  echo "Host: $(hostname) | Usuario: $(whoami)"
  echo "Modo: equilibrado"

  seccion "1. FUENTES DE VERDAD"
  volcar_archivo "$HERMESDIR/SOUL.md"
  volcar_archivo "$HERMESDIR/agents.md"
  volcar_archivo "$HERMESDIR/AGENTS.md"
  volcar_archivo "$HERMESDIR/features.json"
  volcar_archivo "$HERMESDIR/Nexus.md"

  seccion "2. ESTADO RUNTIME"
  volcar_archivo "$HERMESHOME/status.json"
  volcar_archivo "$HERMESHOME/config.yaml"
  volcar_archivo "$HERMESHOME/channel_directory.json"
  volcar_archivo "$HERMESHOME/gateway_state.json"
  volcar_archivo "$HERMESHOME/cron/jobs.json"
  volcar_archivo "$HERMESHOME/memories/USER.md"
  if command -v hermes >/dev/null 2>&1; then
    echo "-- hermes --version --"
    hermes --version 2>/dev/null || true
    echo ""
    echo "-- hermes gateway status --"
    hermes gateway status 2>/dev/null || true
  else
    echo "[AUSENTE] comando hermes no está en PATH"
  fi

  seccion "3. ESTRUCTURA PRINCIPAL"
  echo "-- $HERMESDIR --"
  resumen_archivos "$HERMESDIR" 3
  echo ""
  echo "-- $HERMESHOME --"
  find "$HERMESHOME" -maxdepth 2 -type f \
    ! -path '*/sessions/*' \
    ! -path '*/request_dump*' \
    ! -path '*/bootstrap-cache/*' \
    ! -path '*/cache/*' \
    ! -path '*/hermes-agent/*' \
    ! -name '*.jsonl' \
    ! -name '*.log' \
    ! -name '*.bak-*' \
    | sort

  seccion "4. SKILLS Y MEMORIA"
  echo "-- skills/ (archivos relevantes) --"
  resumen_archivos "$HERMESDIR/skills" 2
  echo ""
  echo "-- memoria/ (archivos relevantes) --"
  resumen_archivos "$HERMESDIR/memoria" 2
  echo ""
  for f in "$HERMESDIR"/skills/*.py "$HERMESDIR"/memoria/*.py "$HERMESDIR"/agents/*.py; do
    [[ -e "$f" ]] || continue
    case "$f" in
      *.py)
        echo "--- BEGIN: $f ---"
        sed -n '1,220p' "$f"
        echo "--- END: $f ---"
      ;;
    esac
  done

  seccion "5. SCRIPTS Y ORQUESTACION"
  volcar_archivo "$HERMESDIR/scripts/resumen_diario.sh"
  volcar_archivo "$HERMESDIR/scripts/dashboard-start.sh"
  volcar_archivo "$HERMESDIR/scripts/mlx-server-start.sh"
  volcar_archivo "$HERMESDIR/scripts/hermes-healthcheck.sh"
  for f in "$HERMESDIR"/scripts/*.sh; do
    [[ -e "$f" ]] || continue
    case "$(basename "$f")" in
      dashboard-start.sh|mlx-server-start.sh|hermes-healthcheck.sh|resumen_diario.sh)
        volcar_archivo "$f"
        ;;
    esac
  done

  seccion "6. PROGRESS Y BACKLOG"
  if [[ -d "$HERMESDIR/progress" ]]; then
    for agent in explorer implementer reviewer orchestrator; do
      dir="$HERMESDIR/progress/$agent"
      echo "-- progress/$agent --"
      if [[ -d "$dir" ]]; then
        ls -1t "$dir"/*.md 2>/dev/null | head -n 2 | while IFS= read -r f; do
          [[ -n "$f" ]] || continue
          volcar_archivo "$f" 100
        done
      else
        echo "[AUSENTE]"
      fi
      echo ""
    done
  else
    echo "[AUSENTE] progress/"
  fi
  if [[ -d "$HERMESDIR/backlog" ]]; then
    echo "-- backlog/ --"
    find "$HERMESDIR/backlog" -maxdepth 2 -type f | sort
  else
    echo "[AUSENTE] backlog/"
  fi

  seccion "7. HISTORIAL RECIENTE"
  if [[ -f "$HERMESDIR/history.md" ]]; then
    tail -n 180 "$HERMESDIR/history.md"
  else
    echo "[AUSENTE] history.md"
  fi

  seccion "8. RESUMEN DE CAMBIOS RECIENTES"
  echo "-- Archivos más grandes del harness (evita binarios y cachés) --"
  listar_grande "$HERMESDIR" 12
  echo ""
  echo "-- Archivos más grandes de ~/.hermes (evita binarios, cachés y sesiones) --"
  listar_grande "$HERMESHOME" 6

  seccion "9. CONFIG Y PRIVADO RELEVANTE"
  for f in "$HERMESDIR/README.md" "$HERMESDIR/READMEes.md" "$HERMESDIR/install.sh" "$HOME/.zshrc" "$HOME/Documents/dotfiles/.zshrc"; do
    [[ -f "$f" ]] && volcar_archivo "$f" 220
  done
  if [[ -d "$HOME/Documents/dotfiles/privado" ]]; then
    echo "-- privado/ (solo inventario, sin credenciales ni blobs) --"
    find "$HOME/Documents/dotfiles/privado" -type f \
      ! -name '*.env' \
      ! -name '*.key' \
      ! -name '*.pem' \
      ! -name '*.p12' \
      ! -name '*.sqlite*' \
      ! -name '*.db' \
      ! -name '*.log' \
      ! -name '*.jsonl' \
      | sort
  fi

  seccion "10. ADVERTENCIAS"
  echo "- Se excluyen sesiones, request dumps, caches, binarios y respaldos pesados."
  echo "- Se priorizan estado, config, scripts y memoria útil."
  echo "- Los módulos Python se capturan en las primeras 220 líneas para mantener el txt útil."

  echo ""
  echo "FIN DEL CONTEXTO: $SALIDA"
} > "$SALIDA" 2>&1

if command -v pbcopy >/dev/null 2>&1; then
  cat "$SALIDA" | pbcopy
fi

echo "✅ Contexto consolidado en: $SALIDA"
echo "📏 Tamaño: $(du -h "$SALIDA" | cut -f1)"
echo "📄 Líneas: $(wc -l < "$SALIDA")"
