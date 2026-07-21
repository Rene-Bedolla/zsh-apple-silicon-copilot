#!/usr/bin/env zsh

function hermes-contexto() {
  local script="$HOME/Documents/dotfiles/hermes/scripts/recuperar-contexto-hermes.sh"

  if [[ ! -x "$script" ]]; then
    echo "Error: no existe o no es ejecutable: $script"
    return 1
  fi

  "$script"
}
