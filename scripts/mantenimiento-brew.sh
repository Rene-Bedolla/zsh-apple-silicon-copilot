#!/usr/bin/env zsh
# -------------------------------------------------------------------
# mantenimiento-brew
# Descripción: Ejecuta el mantenimiento automático semanal de Homebrew.
# Uso: mantenimiento-brew.sh
# -------------------------------------------------------------------
set -euo pipefail

export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"

LOG_DIR="$HOME/Library/Logs/mantenimiento-mac"
mkdir -p "$LOG_DIR"
TS="$(date +%Y%m%d-%H%M%S)"
LOG_FILE="$LOG_DIR/brew-auto-${TS}.log"
SUMMARY_FILE="$LOG_DIR/brew-auto-${TS}.resumen.txt"

ESPACIO_ANTES="$(df -k / | awk 'NR==2 {print $4}')"

run_cmd() {
  print -r -- "[$(date +'%F %T')] $*" | tee -a "$LOG_FILE"
  "$@" >>"$LOG_FILE" 2>&1
}

run_cmd brew update
run_cmd brew upgrade
run_cmd brew cleanup
run_cmd brew autoremove

ESPACIO_DESPUES="$(df -k / | awk 'NR==2 {print $4}')"
DELTA=$(( ESPACIO_DESPUES - ESPACIO_ANTES ))

{
  print -r -- "Modo: brew-auto"
  print -r -- "Espacio libre antes: $ESPACIO_ANTES KB"
  print -r -- "Espacio libre después: $ESPACIO_DESPUES KB"
  print -r -- "Cambio neto: $DELTA KB"
  print -r -- "Log: $LOG_FILE"
} | tee "$SUMMARY_FILE"

exit 0
