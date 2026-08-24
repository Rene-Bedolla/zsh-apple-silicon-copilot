# -------------------------------------------------------------------
# respalda_homebrew
# Descripción: Genera un inventario completo de Homebrew (Brewfile
#              declarativo + manifiesto de texto con versiones) y lo
#              guarda con timestamp en la carpeta de dotfiles de iCloud
#              para poder restaurarlo en el equipo destino tras la
#              restauración de fábrica. Calcula SHA256 para verificar
#              integridad del respaldo (como con los backups de Koha).
# Uso: respalda_homebrew
# -------------------------------------------------------------------
function respalda_homebrew() {
    local DEST_DIR="$HOME/Documents/dotfiles/homebrew"
    local FECHA=$(date +"%Y%m%d-%H%M%S")
    local BREWFILE="$DEST_DIR/Brewfile"
    local MANIFEST="$DEST_DIR/manifiesto_${FECHA}.txt"
    local CHECKSUM="$DEST_DIR/manifiesto_${FECHA}.sha256"

    if ! command -v brew &> /dev/null; then
        echo "❌ Homebrew no está instalado en esta terminal. Nada que respaldar."
        return 1
    fi

    mkdir -p "$DEST_DIR"
    echo "🧠 Sinapsis de Homebrew: mapeando taps, fórmulas, casks y apps de la App Store..."

    # Brewfile declarativo: fuente de verdad para la restauración con 'brew bundle'
    brew bundle dump --file="$BREWFILE" --force --describe

    # Manifiesto legible con versiones exactas instaladas (bitácora / auditoría)
    {
        echo "# Inventario Homebrew — Generado: $(date)"
        echo "# Host: $(scutil --get ComputerName) | Arquitectura: $(uname -m)"
        echo ""
        echo "## Taps"
        brew tap
        echo ""
        echo "## Fórmulas (con versión)"
        brew list --formula --versions
        echo ""
        echo "## Casks (con versión)"
        brew list --cask --versions
        echo ""
        echo "## Apps Mac App Store (mas, si aplica)"
        command -v mas &> /dev/null && mas list || echo "mas no instalado"
    } > "$MANIFEST"

    # Checksum de integridad, misma disciplina que en respaldos de acervo
    shasum -a 256 "$MANIFEST" > "$CHECKSUM"

    echo "✅ Brewfile guardado en:    $BREWFILE"
    echo "✅ Manifiesto guardado en:  $MANIFEST"
    echo "✅ Checksum SHA256 en:      $CHECKSUM"
    echo "📦 Total fórmulas: $(brew list --formula | wc -l | xargs) | Total casks: $(brew list --cask | wc -l | xargs)"
    echo "🔄 iCloud sincronizará estos archivos automáticamente hacia la Mac Mini."
}
