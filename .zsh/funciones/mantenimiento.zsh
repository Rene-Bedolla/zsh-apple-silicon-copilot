#!/usr/bin/env zsh
# -------------------------------------------------------------------
# mantenimiento
# Descripción: Orquesta mantenimiento manual y automatizable para macOS.
# Uso: mantenimiento [brew|optimize|clean|status] [--dry-run]
# -------------------------------------------------------------------
function mantenimiento() {
  emulate -L zsh
  set -euo pipefail

  local modo="${1:-full}"
  local flag="${2:-}"
  local dryrun=0
  [[ "$flag" == "--dry-run" || "$modo" == "--dry-run" ]] && dryrun=1
  [[ "$modo" == "--dry-run" ]] && modo="full"

  local log_dir="$HOME/Library/Logs/mantenimiento-mac"
  mkdir -p "$log_dir"
  local ts="$(date +%Y%m%d-%H%M%S)"
  local log_file="$log_dir/${modo}-${ts}.log"
  local resumen_file="$log_dir/${modo}-${ts}.resumen.txt"

  local espacio_antes espacio_despues delta
  espacio_antes="$(df -k / | awk 'NR==2 {print $4}')"

  run_cmd() {
    print -r -- "[$(date +'%F %T')] $*" | tee -a "$log_file"
    (( dryrun )) && return 0
    "$@" >>"$log_file" 2>&1
  }

  escribir_resumen() {
    print -r -- "$*" | tee -a "$resumen_file"
  }

  brew_autoremove_safe() {
    if brew help | grep -q autoremove; then
      run_cmd brew autoremove
    else
      print -r -- "[INFO] brew autoremove no disponible en esta instalación" | tee -a "$log_file"
    fi
  }

  case "$modo" in
    brew)
      run_cmd brew update
      run_cmd brew upgrade
      run_cmd brew cleanup
      brew_autoremove_safe
      ;;
    optimize)
      run_cmd mo optimize --dry-run
      ;;
    clean)
      run_cmd mo clean --dry-run
      run_cmd brew cleanup
      brew_autoremove_safe
      ;;
    status)
      print -r -- "Mole: $(command -v mo 2>/dev/null || print -r -- 'no encontrado')"
      print -r -- "Homebrew: $(command -v brew 2>/dev/null || print -r -- 'no encontrado')"
      print -r -- "Mole sudo sin prompt:"
      sudo -n true >/dev/null 2>&1 && print -r -- 'OK' || print -r -- 'FAIL'
      return 0
      ;;
    *)
      print -r -- 'Uso: mantenimiento [brew|optimize|clean|status] [--dry-run]' >&2
      return 1
      ;;
  esac

  espacio_despues="$(df -k / | awk 'NR==2 {print $4}')"
  delta=$(( espacio_despues - espacio_antes ))

  escribir_resumen "Modo: $modo"
  escribir_resumen "Dry-run: $dryrun"
  escribir_resumen "Espacio libre antes: $espacio_antes KB"
  escribir_resumen "Espacio libre después: $espacio_despues KB"
  escribir_resumen "Cambio neto: $delta KB"
  escribir_resumen "Log: $log_file"

  print -r -- "✅ Resumen: $resumen_file"
}
