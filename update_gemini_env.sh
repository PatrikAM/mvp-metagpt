#!/usr/bin/env bash
# Synchronizace Gemini API klíče a modelu: zdroj pravdy je metagpt_gemini.env.
# Skript přečte GEMINI_API_KEY a GEMINI_MODEL z env souboru, ověří klíč a model
# reálným voláním generování a pak je zapíše do ~/.metagpt/config2.yaml.
# Použití: upravte hodnoty v metagpt_gemini.env a spusťte bash update_gemini_key.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$SCRIPT_DIR/metagpt_gemini.env"
CFG="$HOME/.metagpt/config2.yaml"
GEM_BASE="https://generativelanguage.googleapis.com/v1beta/openai/"

die()  { printf '\033[1;31m[X] %s\033[0m\n' "$*" >&2; exit 1; }
warn() { printf '\033[1;33m[!] %s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m[OK] %s\033[0m\n' "$*"; }

[[ -f "$ENV_FILE" ]] || die "Chybí $ENV_FILE"

# Čtení jedné hodnoty z env souboru (bez spouštění jeho obsahu jako kódu)
read_env() {
  local name="$1" line value
  line="$(grep -E "^${name}=" "$ENV_FILE" | tail -n 1 || true)"
  value="${line#${name}=}"
  value="${value%\"}"; value="${value#\"}"
  value="${value%\'}"; value="${value#\'}"
  printf '%s' "$value" | tr -d '[:space:]'
}

# 1) Načtení klíče a modelu z env souboru
KEY="$(read_env GEMINI_API_KEY)"
MODEL="$(read_env GEMINI_MODEL)"
[[ -n "$KEY" ]] || die "GEMINI_API_KEY je v $ENV_FILE prázdný nebo chybí"
[[ "$KEY" != "DUMMY_KEY_REPLACE_ME" ]] || die "V $ENV_FILE je stále placeholder, vložte skutečný klíč"
[[ -n "$MODEL" ]] || die "GEMINI_MODEL je v $ENV_FILE prázdný nebo chybí"
ok "Načteno z $ENV_FILE: model=$MODEL"

# 2) Ověření reálným voláním generování (seznam modelů klíč neověřuje)
echo "Ověřuji klíč a model $MODEL ..."
TMP_JSON="$(mktemp)"
trap 'rm -f "$TMP_JSON"' EXIT
HTTP_CODE="$(curl -s --connect-timeout 10 --max-time 60 \
  -o "$TMP_JSON" -w '%{http_code}' \
  "${GEM_BASE}chat/completions" \
  -H "Authorization: Bearer $KEY" \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"$MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"Řekni ahoj\"}]}" || echo "000")"

case "$HTTP_CODE" in
  200) ok "Klíč i model fungují." ;;
  000) die "Nepodařilo se spojit s Gemini API (timeout nebo síť). Zkuste to znovu." ;;
  503) warn "Model $MODEL je přetížený (503). Klíč je pravděpodobně v pořádku, zkuste jiný model nebo později." ;;
  401|403) die "Klíč byl odmítnut (HTTP $HTTP_CODE). Vytvořte nový v https://aistudio.google.com/apikey" ;;
  404) die "Model $MODEL neexistuje nebo k němu nemáte přístup (HTTP 404). Zkontrolujte GEMINI_MODEL." ;;
  *) die "Neočekávaná odpověď HTTP $HTTP_CODE: $(head -c 300 "$TMP_JSON")" ;;
esac

# 3) Synchronizace klíče a modelu do MetaGPT konfigurace
[[ -f "$CFG" ]] || die "$CFG neexistuje. Nejdřív spusťte setup_metagpt_gemini.sh."
cp "$CFG" "$CFG.bak.$(date +%s)"
KEY="$KEY" MODEL="$MODEL" CFG="$CFG" python3 - <<'PY'
import os, re, pathlib
p = pathlib.Path(os.environ["CFG"])
key = os.environ["KEY"]
model = os.environ["MODEL"]
text = p.read_text(encoding="utf-8")
text, n_key = re.subn(r'^(\s*api_key:\s*).*$', lambda m: m.group(1) + f'"{key}"', text, flags=re.M)
text, n_model = re.subn(r'^(\s*model:\s*).*$', lambda m: m.group(1) + f'"{model}"', text, flags=re.M)
if n_key == 0 or n_model == 0:
    raise SystemExit("V config2.yaml chybí řádek api_key nebo model, upravte ručně.")
p.write_text(text, encoding="utf-8")
PY
chmod 600 "$CFG"
ok "Klíč a model synchronizovány do $CFG"
echo "Hotovo. MetaGPT použije tyto hodnoty při dalším spuštění."