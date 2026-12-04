#!/usr/bin/env bash
# Instalace MetaGPT + konfigurace Gemini API (free tier) + diagnostika rate limitu a costs logu.
# Konfigurace se načítá ze souboru metagpt_gemini.env ve stejné složce jako tento skript.
# Použití:
#   bash setup_metagpt_gemini.sh [--test] [--no-throttle]
set -euo pipefail

# ---------- načtení konfigurace ----------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_FILE="$SCRIPT_DIR/metagpt_gemini.env"
if [[ -f "$ENV_FILE" ]]; then
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  # soubor obsahuje API klíč, omezíme práva
  chmod 600 "$ENV_FILE" 2>/dev/null || true
else
  echo "[!] Chybí $ENV_FILE, používám výchozí hodnoty." >&2
fi

log()  { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m[!] %s\033[0m\n' "$*"; }
die()  { printf '\033[1;31m[X] %s\033[0m\n' "$*" >&2; exit 1; }

# Výchozí hodnoty, pokud by v env souboru něco chybělo
GEMINI_MODEL="${GEMINI_MODEL:-gemini-3.8-flash}"
RPM_LIMIT="${RPM_LIMIT:-15}"
RPD_LIMIT="${RPD_LIMIT:-500}"
TPM_LIMIT="${TPM_LIMIT:-250000}"
TEMPERATURE="${TEMPERATURE:-0.2}"
# per-model routing (run_team.py) — bez vyplněné hodnoty se použije GEMINI_MODEL
GEMINI_MODEL_PLANNING="${GEMINI_MODEL_PLANNING:-$GEMINI_MODEL}"
GEMINI_MODEL_CODE="${GEMINI_MODEL_CODE:-$GEMINI_MODEL}"
GEM_BASE="${GEM_BASE:-https://generativelanguage.googleapis.com/v1beta/openai/}"
VENV="${VENV:-$HOME/.venvs/metagpt}"
CFG_DIR="${CFG_DIR:-$HOME/.metagpt}"

# --- validace číselných limitů (numerické, nezáporné) ---
for _var in RPM_LIMIT RPD_LIMIT TPM_LIMIT \
            RPM_LIMIT_PLANNING RPD_LIMIT_PLANNING TPM_LIMIT_PLANNING \
            RPM_LIMIT_CODE RPD_LIMIT_CODE TPM_LIMIT_CODE; do
  _val="${!_var:-}"
  [[ -z "$_val" ]] && continue   # per-model limity jsou volitelné
  if ! printf '%s' "$_val" | grep -qE '^[0-9]+(\.[0-9]+)?$'; then
    die "$_var='$_val' v metagpt_gemini.env není nezáporné číslo."
  fi
done
unset _var _val

CFG="$CFG_DIR/config2.yaml"
REPORT="$HOME/metagpt_diagnostika.txt"
RUN_TEST=0
NO_THROTTLE=0
for arg in "$@"; do
  case "$arg" in
    --test) RUN_TEST=1 ;;
    --no-throttle) NO_THROTTLE=1 ;;
    *) die "Neznámý argument: $arg (povoleny: --test, --no-throttle)" ;;
  esac
done
THROTTLE_SRC="$SCRIPT_DIR/gemini_throttle.py"

# Placeholder z env souboru se bere jako "klíč nezadán"
if [[ -z "${GEMINI_API_KEY:-}" || "${GEMINI_API_KEY:-}" == "DUMMY_KEY_REPLACE_ME" ]]; then
  GEMINI_API_KEY=""
fi

# ---------- 1) Python 3.9–3.11 (MetaGPT nepodporuje 3.12+) ----------
log "Hledám vhodný Python (MetaGPT vyžaduje 3.9–3.11)"
PY_BIN=""
for cand in python3.11 python3.10 python3.9; do
  if command -v "$cand" >/dev/null 2>&1; then
    PY_BIN="$cand"
    break
  fi
done
if [[ -z "$PY_BIN" ]]; then
  die "Nenašel jsem Python 3.9–3.11. Nainstalujte např.: brew install python@3.11"
fi
echo "Používám: $PY_BIN ($($PY_BIN --version 2>&1))"

# ---------- 2) Virtualenv + MetaGPT ----------
log "Instalace MetaGPT do virtualenv: $VENV"
# Pokud existující venv běží na nesprávném Pythonu, je třeba ho znovu vytvořit
if [[ -x "$VENV/bin/python" ]]; then
  VENV_VER="$("$VENV/bin/python" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || echo "?")"
  case "$VENV_VER" in
    3.9|3.10|3.11) echo "Existující venv: Python $VENV_VER (OK)" ;;
    *) warn "Venv má Python $VENV_VER (nepodporováno MetaGPT) — zakládám znovu."
       rm -rf "$VENV" ;;
  esac
fi
"$PY_BIN" -m venv "$VENV"
# shellcheck disable=SC1091
source "$VENV/bin/activate"
pip install --upgrade pip >/dev/null

# 1. pokus: běžná instalace — na některých platformách (macOS Apple Silicon)
#    selže, protože lancedb nemá pro danou platformu wheel.
#    POZOR: kontrola musí jít po nainstalované distribuci (metadata), ne po
#    importu — prázdný ./metagpt/ adresář (artefakty běhu MetaGPT) totiž
#    shadowuje balíček jako namespace-package a import "uspěje" naprázdno.
#    Pokud je metagpt už nainstalován, celou instalaci přeskočíme.
if python3 -c 'import importlib.metadata as m; m.version("metagpt")' >/dev/null 2>&1; then
  echo "MetaGPT je již nainstalován, přeskakuji instalaci."
elif ! pip install metagpt; then
  warn "Standardní instalace selhala (typicky pin lancedb==0.4.0 bez wheelu)."
  warn "Zkuším alternativní cestu: metagpt --no-deps + pinnuté závislosti."
  pip install --no-deps metagpt
  # přesné piny z METADATA metagpt, jen bez lancedb (nemá wheel pro macOS arm64)
  METADATA="$(python -c "import importlib.metadata as m; print(m.distribution('metagpt')._path)")/METADATA"
  PINNED="$(grep '^Requires-Dist:' "$METADATA" | sed 's/^Requires-Dist: //;s/ //g' \
    | grep -v '^lancedb' | grep -v ';' | tr '\n' ' ')"
  # click==8.1.8 (typer 0.9.0 nefunguje s click>=8.2), httpx==0.27.2 (openai 1.x bez 'proxies' v httpx>=0.28)
  # Instalace po menších blocích — při instalaci všech pinů najednou se na čerstvém
  # venv pip zasekne na "resolution-too-deep" (dlouhodobé řetězce verzí).
  ALL_REQS=($PINNED 'click==8.1.8' 'httpx==0.27.2')
  CHUNK=()
  for req in "${ALL_REQS[@]}"; do
    CHUNK+=("$req")
    if [[ ${#CHUNK[@]} -eq 10 ]]; then
      pip install "${CHUNK[@]}" || die "Instalace závislostí selhala u: ${CHUNK[*]}"
      CHUNK=()
    fi
  done
  if [[ ${#CHUNK[@]} -gt 0 ]]; then
    pip install "${CHUNK[@]}" || die "Instalace závislostí selhala u: ${CHUNK[*]}"
  fi
fi

# PyPI backport dataclasses==0.6 nechává stopy po pip instalacích:
# shadowuje stdlib v sys.path, na py3.10+ rozbíjí dataclass(slots=True) (annotated_types/pydantic)
if [[ "$("$PY_BIN" -c 'import sys; print(sys.version_info >= (3, 10))' 2>/dev/null)" == "True" ]]; then
  pip uninstall -y dataclasses >/dev/null 2>&1 || true
fi

metagpt --help >/dev/null 2>&1 || true

# ---------- 3) API klíč ----------
log "Gemini API klíč"
if [[ -z "$GEMINI_API_KEY" ]]; then
  read -rsp "Vložte Gemini API klíč (z Google AI Studio): " GEMINI_API_KEY; echo
fi
[[ -n "$GEMINI_API_KEY" ]] || die "Klíč je prázdný"

# ---------- 4) Ověření modelu a API klíče ----------
log "Ověřuji dostupnost modelu '$GEMINI_MODEL' a platnost klíče"
MODELS_JSON="$(curl -s --max-time 30 -H "Authorization: Bearer $GEMINI_API_KEY" "${GEM_BASE%/}/models" || true)"
ERR_JSON="$(printf '%s' "$MODELS_JSON" | python3 -c 'import json,sys
try:
  d=json.load(sys.stdin)
  e=d.get("error")
  if e: print(e.get("code",""),"|",e.get("status",""),"|", (e.get("message","") or "")[:200])
except Exception:
  pass' 2>/dev/null || true)"
if [[ -n "$ERR_JSON" ]]; then
  warn "API vrátilo chybu: $ERR_JSON"
  if printf '%s' "$ERR_JSON" | grep -qE 'UNAUTHENTICATED|PERMISSION_DENIED|ACCESS_TOKEN_TYPE'; then
    die "API klíč neplatí (401). Klíče začínající 'AQ.' jsou krátkodobé/express tokeny —
vygenerujte si v AI Studio (https://aistudio.google.com/apikey) klasický
API klíč začínající 'AIza...' a vložte ho do $ENV_FILE (GEMINI_API_KEY)."
  fi
fi
check_model() {
  # $1 = název modelu, $2 = popis (pro chybové hlášky)
  local model="$1" label="$2"
  if printf '%s' "$MODELS_JSON" | grep -q "\"$model\"\|models/$model\|/$model\""; then
    echo "Model $label '$model' nalezen a klíč platí."
  else
    warn "Model $label '$model' nebyl v seznamu modelů nalezen."
    warn "Zkontrolujte název v AI Studiu nebo v metagpt_gemini.env."
  fi
}
check_model "$GEMINI_MODEL" "(výchozí, GEMINI_MODEL)"
# per-model routing (run_team.py) — validujeme jen modely odlišné od výchozího
if [[ "$GEMINI_MODEL_PLANNING" != "$GEMINI_MODEL" ]]; then
  check_model "$GEMINI_MODEL_PLANNING" "(planning/QA, GEMINI_MODEL_PLANNING)"
fi
if [[ "$GEMINI_MODEL_CODE" != "$GEMINI_MODEL" && "$GEMINI_MODEL_CODE" != "$GEMINI_MODEL_PLANNING" ]]; then
  check_model "$GEMINI_MODEL_CODE" "(kód, GEMINI_MODEL_CODE)"
fi

# ---------- 5) Konfigurace MetaGPT ----------
log "Zapisuji konfiguraci: $CFG"
# validace teploty (pydantic čeká float v <0,2>)
if ! printf '%s' "$TEMPERATURE" | grep -qE '^[0-9]+(\.[0-9]+)?$'; then
  die "TEMPERATURE='$TEMPERATURE' není číslo (očekávám 0.0–2.0, viz metagpt_gemini.env)"
fi
if python3 -c "import sys; sys.exit(0 if 0.0 <= float('$TEMPERATURE') <= 2.0 else 1)"; then
  :
else
  die "TEMPERATURE=$TEMPERATURE je mimo rozsah 0.0–2.0"
fi
mkdir -p "$CFG_DIR"
if [[ -f "$CFG" ]]; then
  cp "$CFG" "$CFG.bak.$(date +%s)"
fi
cat > "$CFG" <<EOF
llm:
  api_type: "openai"              # Gemini přes OpenAI-kompatibilní endpoint
  base_url: "$GEM_BASE"
  api_key: "$GEMINI_API_KEY"
  model: "$GEMINI_MODEL"
  temperature: $TEMPERATURE
  stream: false                   # POVINNÉ: streamovaná odpověď nemá usage — bez
                                  # toho throttler nic nezaloguje (tokeny, runtime)
EOF
chmod 600 "$CFG"

# ---------- 6) RPM throttle (důležité pro free tier) ----------
# MetaGPT 0.8.x nemá žádný vestavěný rate limit a role volají LLM paralelně.
# gemini_throttle.py ozábačkoval create() a vynutí min. mezeru 60/RPM s
# + backoff na 429. Instalace je idempotentní.
if [[ $NO_THROTTLE -eq 1 ]]; then
  warn "Throttle vypnut (--no-throttle). Pozor na 429 a utracenou kvótu."
else
  log "Instaluji throttle do venv (RPM=${RPM_LIMIT}, RPD=${RPD_LIMIT}, TPM=${TPM_LIMIT}; per-model limity přebírá throttler z env za běhu)"
  SP="$(python3 -c 'import site; print(site.getsitepackages()[0])')"
  sed -e "s/__DEFAULT_RPM__/${RPM_LIMIT}/" \
      -e "s/__RPD_LIMIT__/${RPD_LIMIT}/" \
      -e "s/__TPM_LIMIT__/${TPM_LIMIT}/" \
      "$THROTTLE_SRC" > "$SP/gemini_throttle.py"
  LAUNCHER="$VENV/bin/metagpt"
  # portabilní vložení importu (BSD i GNU): přes awk do temp souboru
  if [[ -f "$LAUNCHER" ]] && ! grep -q 'gemini_throttle' "$LAUNCHER"; then
    TMP_LAUNCHER="$(mktemp)"
    awk '{print} /^import sys$/ && !done {print "import gemini_throttle  # noqa: F401  transparentni RPM throttle"; done=1}' \
      "$LAUNCHER" > "$TMP_LAUNCHER"
    mv "$TMP_LAUNCHER" "$LAUNCHER"
    chmod 755 "$LAUNCHER"   # mktemp hází 600, launcher musí zůstat spustitelný
  fi
  # ověření instalované kopie: z cílového adresáře, aby se nenačetl
  # kandidát z projektu s nevyplněným placeholderem
  if ( cd "$SP" && python3 -c 'import gemini_throttle' ); then
    echo "Throttle aktivní (default RPM=${RPM_LIMIT}, RPD=${RPD_LIMIT}, TPM=${TPM_LIMIT}; přebitelné env GEMINI_RPM/GEMINI_RPD/GEMINI_TPM a GEMINI_*_<MODEL>)."
  else
    die "gemini_throttle se v $SP nenainstaloval/idle se nezaimportoval"
  fi
  rm -f "$HOME/metagpt_throttle.env"   # starý neplatný soubor z dřívějších verzí skriptu
fi

# ---------- 6b) Diagnostika: rate limit a costs logger ----------
log "Hledám nastavení rate limitu a costs logu v kódu MetaGPT"
PKG_DIR="$(python3 -c 'import metagpt,os;print(os.path.dirname(metagpt.__file__))')"
{
  echo "Diagnostika MetaGPT ($(date))"
  echo "Balíček: $PKG_DIR"
  echo
  echo "--- Výskyty cost manager / costs logu ---"
  grep -rniE "cost_manager|costmanager|total_cost|cost\.log|costs" "$PKG_DIR" --include=*.py | head -n 80 || true
  echo
  echo "--- Konfigurační klíče (config2.yaml schema) ---"
  grep -rniE "rpm|max_retries|timeout" "$PKG_DIR/config2.py" "$PKG_DIR/config.py" 2>/dev/null || true
} > "$REPORT"
echo "Výsledek uložen do: $REPORT"

# ---------- 7) Volitelný testovací běh (spotřebuje kvótu) ----------
if [[ $RUN_TEST -eq 1 ]]; then
  log "Testovací běh (malý projekt)"
  START=$(date +%s)
  metagpt "Vytvoř jednoduchou CLI kalkulačku v Pythonu" --n-round 1 || warn "Běh skončil chybou (zkontrolujte limit 429)"
  END=$(date +%s)
  echo "Doba běhu: $((END-START)) s"

  log "Hledám costs logy po běhu"
  find "$CFG_DIR" "$PWD" -maxdepth 4 -type f \( -name "*.log" -o -name "*cost*" \) \
    -mmin -30 2>/dev/null | tee -a "$REPORT" || true
  echo "Pokud nic nenajdete, hledejte ve výstupu běhu řádky s 'cost' / 'Total'."
fi

log "Hotovo"
echo "Aktivace prostředí:  source $VENV/bin/activate"
echo "Spuštění:            metagpt \"Váš požadavek\" --n-round 2"
echo "Role-routing:        .venv/bin/python run_team.py \"...\" (planning: $GEMINI_MODEL_PLANNING, kód: $GEMINI_MODEL_CODE)"
echo "Throttle:            aktivní (RPM=${RPM_LIMIT}, RPD=${RPD_LIMIT}, TPM=${TPM_LIMIT});"
echo "                     dočasné přenastavení: GEMINI_RPM=10 metagpt ..."
echo "                     vypnutí: bash $0 --no-throttle (nebo GEMINI_RPM=0)"
echo
echo "Fallback: pokud MetaGPT nebude vyhovovat, zkuste ChatDev:"
echo "  git clone https://github.com/OpenBMB/ChatDev && cd ChatDev && pip install -r requirements.txt"
echo "  export OPENAI_API_KEY=\"\$GEMINI_API_KEY\" OPENAI_API_BASE=\"$GEM_BASE\"   # ověřte v dokumentaci ChatDev"