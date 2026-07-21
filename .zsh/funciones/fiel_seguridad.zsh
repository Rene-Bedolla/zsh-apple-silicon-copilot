# ---------------------------------------------------------------------
# blindaFIEL / revelaFIEL
# Descripción: Empaqueta y cifra (o descifra) los archivos de la FIEL
#              (.cer, .key) con AES-256-CBC + PBKDF2, generando un
#              contenedor portable para USB con checksum SHA-256.
# Uso: blindaFIEL /Volumes/USB_C/FIEL_LOBR870603S14_20260629170518
#      revelaFIEL /Volumes/USB_C/FIEL_LOBR870603S14_20260629170518/fiel_bunker.enc ~/tmp
# ---------------------------------------------------------------------

function blindaFIEL() {
  if [[ -z "$1" ]]; then
    echo "❌ Uso: blindaFIEL <carpeta_con_FIEL_en_USB>"
    return 1
  fi

  local carpeta="$1"
  local tmpzip="/tmp/fiel_$$.zip"
  local salida="${carpeta}/fiel_bunker.enc"
  local checksum="${carpeta}/fiel_bunker.sha256"

  if [[ ! -d "$carpeta" ]]; then
    echo "❌ No existe la carpeta: $carpeta"
    return 1
  fi

  echo "🧠 Empaquetando material genético digital (cer/key) en un solo cromosoma..."
  zip -j -q "$tmpzip" "$carpeta"/*.cer "$carpeta"/*.key 2>/dev/null

  if [[ ! -s "$tmpzip" ]]; then
    echo "❌ No se encontraron archivos .cer/.key en $carpeta"
    return 1
  fi

  echo "🔐 Aplicando cifrado AES-256-CBC con PBKDF2 (600,000 iteraciones)..."
  echo "   Se te pedirá una contraseña MAESTRA (distinta a la clave de tu FIEL)."
  openssl enc -aes-256-cbc -salt -pbkdf2 -iter 600000 -md sha256 \
    -in "$tmpzip" -out "$salida" -e

  if [[ $? -ne 0 ]]; then
    echo "❌ Falló el cifrado. Abortando sin dejar residuos."
    rm -f "$tmpzip"
    return 1
  fi

  shasum -a 256 "$salida" | awk '{print $1}' > "$checksum"

  echo "🧹 Sobrescribiendo el zip temporal (APFS es copy-on-write, no hay borrado seguro real)..."
  dd if=/dev/urandom of="$tmpzip" bs=1k count=$(( $(stat -f%z "$tmpzip") / 1024 + 1 )) 2>/dev/null
  rm -f "$tmpzip"

  echo "✅ Bóveda creada: $salida"
  echo "✅ Checksum de integridad: $checksum"
  echo "⚠️  Ahora borra los .cer/.key sueltos de la USB (quedaron dentro del bunker)."
}

function revelaFIEL() {
  if [[ -z "$1" || -z "$2" ]]; then
    echo "❌ Uso: revelaFIEL <archivo.enc> <carpeta_destino>"
    return 1
  fi

  local origen="$1"
  local destino="$2"
  local tmpzip="/tmp/fiel_out_$$.zip"

  mkdir -p "$destino"
  echo "🔑 Descifrando bóveda, ingresa la contraseña MAESTRA..."
  openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 \
    -in "$origen" -out "$tmpzip"

  if [[ $? -ne 0 ]]; then
    echo "❌ Contraseña incorrecta o archivo corrupto."
    rm -f "$tmpzip"
    return 1
  fi

  unzip -o -q "$tmpzip" -d "$destino"
  dd if=/dev/urandom of="$tmpzip" bs=1k count=$(( $(stat -f%z "$tmpzip") / 1024 + 1 )) 2>/dev/null
  rm -f "$tmpzip"

  echo "✅ FIEL restaurada en: $destino"
}
