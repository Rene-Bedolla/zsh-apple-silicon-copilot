#!/usr/bin/env zsh
# ==============================================================================
# ARCHIVO: mlx_ia.zsh
# PROPÓSITO: Interfaz interactiva de IA Local (MLX) usando Qwen3.5
#            vía wrapper HTTP que limpia razonamiento interno.
# ==============================================================================

# Elimina alias previo si existe para permitir la función
unalias conversar 2>/dev/null

# Ruta al script de chat en Hermes
HERMES_CHAT_QWEN="$HOME/Documents/dotfiles/hermes/scripts/chat_qwen.py"

# -------------------------------------------------------------------
# conversar()
# Menú interactivo para iniciar chats con IA usando diferentes perfiles
# sobre el mismo modelo Qwen3.5-4B-OptiQ-4bit, sin mostrar "Thinking Process".
# -------------------------------------------------------------------
conversar() {
  if [[ ! -x "$HERMES_CHAT_QWEN" ]]; then
    echo "❌ No se encontró el script de chat en:"
    echo "   $HERMES_CHAT_QWEN"
    echo "   Verifica que exista y sea ejecutable."
    return 1
  fi

  echo ""
  echo "  ╔══════════════════════════════════════════════════════════╗"
  echo "  ║          🤖  IA LOCAL · MLX · Qwen3.5                    ║"
  echo "  ╠══════════════════════════════════════════════════════════╣"
  echo "  ║  1) rápido    Consultas cortas y definiciones            ║"
  echo "  ║  2) código    Debug, scripts, arquitectura               ║"
  echo "  ║  3) max       Análisis largo, conversación extendida     ║"
  echo "  ║  4) creativo  Brainstorming e ideas abiertas             ║"
  echo "  ║  5) preciso   Datos exactos, traducción, SQL             ║"
  echo "  ╚══════════════════════════════════════════════════════════╝"
  echo ""
  echo -n "  Modo [1-5]: "
  read modo
  echo ""

  local perfil="rapido"
  case $modo in
    1) perfil="rapido" ;;
    2) perfil="codigo" ;;
    3) perfil="max" ;;
    4) perfil="creativo" ;;
    5) perfil="preciso" ;;
    *)
      echo "  ❌ Opción no válida. Elige un número entre 1 y 5."
      return 1
      ;;
  esac

  echo "  🧠 Iniciando modo '$perfil' con Qwen3.5 (sin razonamiento visible)..."
  echo "  Escribe tu pregunta y presiona Enter. Ctrl+D para salir."
  echo ""

  # Se usa un here-doc para mantener el control desde Zsh,
  # pero el contenido real se lee desde stdin en el script Python.
  python3 "$HERMES_CHAT_QWEN" --modo "$perfil"
}

# Utilidades no interactivas (mantienen mlx_lm.generate por si lo necesitas)
alias conversar-generar='mlx_lm.generate --model mlx-community/Qwen3.5-4B-OptiQ-4bit --max-tokens 3000 --temp 0.6 --top-p 0.9'
alias conversar-medidor='mlx_lm.generate --model mlx-community/Qwen3.5-4B-OptiQ-4bit --max-tokens 2000 --temp 0.6 --top-p 0.9 --verbose'
