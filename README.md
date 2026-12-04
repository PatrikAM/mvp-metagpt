# MetaGPT + Google Gemini (OpenAI-compatible endpoint) — setup & usage

A small setup (one install script + one config file) that installs [MetaGPT](https://github.com/geekan/MetaGPT) into an
isolated virtualenv, wires it to the Gemini API (free tier), and transparently throttles
LLM requests so parallel MetaGPT roles don't blow your rate limits.

## Files

| File | Purpose |
|---|---|
| `setup_metagpt_gemini.sh` | The whole install/update pipeline (idempotent — safe to rerun) |
| `metagpt_gemini.env` | **Your configuration** — model, rate limits, API key. Edit this, not the script. **Git-ignored** (holds the key) |
| `metagpt_gemini.env.example` | Template of the env file for new machines — copy to `metagpt_gemini.env` and fill in |
| `gemini_throttle.py` | Source of the RPM/throttle + usage logger; `setup_metagpt_gemini.sh` installs it into the venv |
| `run_team.py` | Runs the MetaGPT software-company team with per-role models (planning vs code) and per-model limits; auto-sets `GEMINI_RUN_ID` |
| `.gitignore` | Keeps secrets (`metagpt_gemini.env`, `*.env.bak`), `.venv/`, and MetaGPT run artifacts (`workspace/`, `metagpt/`, `meta/`, logs) out of version control |

Artifacts created by the script (not in this repo):

- `.venv/` — Python 3.11 virtualenv with MetaGPT + pinned dependencies
- `~/.metagpt/config2.yaml` — MetaGPT config (written from `metagpt_gemini.env`, `chmod 600`)
- `~/metagpt_diagnostika.txt` — diagnostics report about cost logging in MetaGPT internals

## Prerequisites

- Python **3.9, 3.10 or 3.11** available as `python3.11` / `python3.10` / `python3.9`.
  MetaGPT does **not** support Python 3.12+. On macOS:
  `brew install python@3.11`
- `curl` (for the API key/model check)
- A Gemini API key ([Google AI Studio → Get API key](https://aistudio.google.com/apikey)).
  Permanent keys start with `AIza…`. **Keys starting with `AQ.` are short-lived
  tokens — they expire within minutes.** Put an `AIza…` key in the env file.

## The `metagpt_gemini.env` configuration file

All user-tunable values live here; the setup script and the throttle read this file —
never edit the script itself to change behavior.

| Key | Meaning | Example / default |
|---|---|---|
| `GEMINI_MODEL` | Model name your API key will use. Must exist for your key — the script validates it (and `GEMINI_MODEL_PLANNING` / `GEMINI_MODEL_CODE`) against the live model list. Google retires models regularly (`gemini-2.5-flash` already returns 404 for new users), so check the current list: `curl -s -H "Authorization: Bearer $KEY" "$GEM_BASE/models"` | `"gemini-3.5-flash-lite"` |
| `GEMINI_API_KEY` | Your Gemini API key, stored in plaintext in this file. `AQ.…` keys are short-lived tokens — always prefer a permanent `AIza…` key from AI Studio. If left as `DUMMY_KEY_REPLACE_ME` or empty, the script asks for the key at setup with hidden input | `"AIza…"` |
| `RPM_LIMIT` | Requests per minute your key may make. Used to compute the throttle gap `60 / RPM_LIMIT` seconds and baked into the installed throttler as its default | `15` (examples in AI Studio show as low as 5) |
| `RPD_LIMIT` | Requests per **day** quota, shown in AI Studio. Enforced by the throttler per model (80 % warning, run stops when crossed) as the fallback for models without a per-model override | `500` |
| `TPM_LIMIT` | Tokens per minute quota, shown in AI Studio. Enforced per model as the fallback — the throttler warns on stderr when the current minute exceeds it | `250000` |
| `TEMPERATURE` | LLM sampling temperature written into `config2.yaml`. `0` = deterministic, higher = more creative. For code generation keep it low. Validated by the script: number in `0.0–2.0` | `0.2` |
| `GEM_BASE` | Gemini's OpenAI-compatible endpoint (must keep the trailing-slash style; the script appends `models` etc. safely) | `"https://generativelanguage.googleapis.com/v1beta/openai/"` |
| `VENV` | Where the virtualenv is created. Relative name resolves inside the script's directory; if the key is missing the script defaults to `$HOME/.venvs/metagpt` | `"$SCRIPT_DIR/.venv"` |
| `CFG_DIR` | Where the MetaGPT config `config2.yaml` is written. Fall back: script defaults to `$HOME/.metagpt` if the key is missing | `"$HOME/.metagpt"` |

Role-routing keys (`GEMINI_MODEL_PLANNING`, `GEMINI_MODEL_CODE`, `RPM_LIMIT_PLANNING/CODE`,
`RPD_LIMIT_PLANNING/CODE`, `TPM_LIMIT_PLANNING/CODE`) live in this file too — see
*Role-based model routing* below.

Runtime environment overrides (no file edit needed): `GEMINI_RPM` / `GEMINI_RPD` /
`GEMINI_TPM` (global limits for one run), `GEMINI_<LIMIT>_<MODEL>` (per-model),
`GEMINI_RUN_ID` (run identifier for the usage log), `GEMINI_USAGE_LOG` (path of the
usage log, default `~/.metagpt/gemini_usage.jsonl`).

Notes:

- Every value has a sane fallback in the script (`${VAR:-default}`), so a partially
  filled env file still runs — but model name and key are effectively required.
- Keep it `chmod 600` (the script enforces this — the file holds your key).
- After changing **any** key here, rerun `bash setup_metagpt_gemini.sh`.

### Changing / rotating the API key

1. (If the old key leaked or you no longer trust it) Go to
   [aistudio.google.com/apikey](https://aistudio.google.com/apikey), delete the old key
   and create a new one — old keys stop working immediately, nothing else to update.
2. Put the new key into `metagpt_gemini.env`:
   ```bash
   # manual edit
   $EDITOR metagpt_gemini.env
   ```
   or set the line to `GEMINI_API_KEY="DUMMY_KEY_REPLACE_ME"` and let the setup script
   prompt you for the key with hidden input on the next run.
3. Rerun the setup so `~/.metagpt/config2.yaml` gets the new key:
   ```bash
   bash setup_metagpt_gemini.sh
   ```
   The script verifies the new key against the live API ("Model nalezen a klíč platí")
   before writing the config — you get proof it works, not a guess.
4. Rotating invalidates old keys: any other place using the old key (other scripts,
   other machines' `config2.yaml`) must be updated the same way. The script's
   timestamped backups of `config2.yaml` still contain old keys — delete them
   (`~/.metagpt/config2.yaml.bak.*`) if that bothers you.

**When to rotate:** the key was pasted into a chat/screenshot, committed to a repo,
stored on a shared machine, or a `AQ.`-style token stopped working. Rotation is free
and takes a minute — treat "I'm not sure who saw it" as a yes.

## Install

```bash
bash setup_metagpt_gemini.sh
```

The script:

1. Picks the newest supported interpreter (3.11 → 3.10 → 3.9), dies with clear instructions if none exists
2. Creates `.venv` (recreates it automatically if it was built with an unsupported Python)
3. Installs MetaGPT:
   - first tries plain `pip install metagpt`,
   - if that fails (typical on macOS Apple Silicon, where MetaGPT's pinned `lancedb==0.4.0`
     has no wheel), it falls back to `metagpt --no-deps` + MetaGPT's exact dependency pins
     from its own metadata, installed in chunks of 10 to avoid pip's `resolution-too-deep`,
     plus compatibility pins (`click==8.1.8`, `httpx==0.27.2`)
   - removes the harmful PyPI `dataclasses==0.6` backport if it got pulled in
4. Reads `metagpt_gemini.env`, asks for the API key (hidden input) if the file doesn't hold one;
   validates all `RPM_LIMIT*` / `RPD_LIMIT*` / `TPM_LIMIT*` keys (global and per-group) as
   non-negative numbers and dies on a bad value
5. Validates the key **and all model names** (default + planning + code groups) against the
   live API (`GET <GEM_BASE>/models`); prints the exact API error and stops on invalid keys
6. Writes `~/.metagpt/config2.yaml` (api_type `openai` + Gemini's OpenAI-compatible
   endpoint) — a timestamped backup of the previous config is kept
7. Installs the RPM throttle into the venv and patches the `metagpt` launcher to load it
8. Writes the diagnostics report

### Recommended options

| Command | What it does |
|---|---|
| `bash setup_metagpt_gemini.sh --test` | Runs a small generation at the end (consumes free-tier quota) |
| `bash setup_metagpt_gemini.sh --no-throttle` | Skips throttle installation |

## Token usage log

The throttler records every (non-streamed) LLM response to
`~/.metagpt/gemini_usage.jsonl` — one JSON line per call, surviving across runs:

```json
{"date": "2026-11-25", "ts": "...", "run_id": "kalkulacka-20261201-100000",
 "model": "gemini-3.5-flash-lite",
 "prompt_tokens": 1234, "completion_tokens": 567, "total_tokens": 1801,
 "runtime": 2.34, "rate_limit_pause": 11.5, "rate_limit_pauses": 2,
 "requests_today": 3, "tokens_today": 5400}
```

Field meanings:

| Field | Meaning |
|---|---|
| `run_id` | Identifier of the run/project. `run_team.py` sets it automatically (`<slug-of-idea>-<timestamp>`, overridable via `--run-id`); plain `metagpt` runs can set `GEMINI_RUN_ID` themselves, otherwise the field is empty |
| `runtime` | Seconds the LLM call itself took (throttle waiting not included) |
| `rate_limit_pause` | Total seconds this call spent waiting — throttle-slot gaps plus 429 backoff |
| `rate_limit_pauses` | Number of waits > 0 for this call |

Per-run / per-project views:

```bash
# totals for one run (run_id from the run_team.py output)
grep '"run_id": "kalkulacka-20261201-100000"' ~/.metagpt/gemini_usage.jsonl | \
  python3 -c 'import json,sys
t=s=p=0.0; n=0
for line in sys.stdin:
    d=json.loads(line); n+=1
    t+=d["total_tokens"]; s+=d["runtime"]; p+=d["rate_limit_pause"]
print(f"calls={n} tokens={t:.0f} llm_time={s:.1f}s rate_limit_wait={p:.1f}s")'

# all runs today, with per-run totals
python3 -c 'import json,os,collections
agg=collections.defaultdict(lambda: [0,0,0.0,0.0])
for line in open(os.path.expanduser("~/.metagpt/gemini_usage.jsonl")):
    d=json.loads(line)
    a=agg[d.get("run_id") or "(no run_id)"]
    a[0]+=1; a[1]+=d["total_tokens"]; a[2]+=d.get("runtime") or 0; a[3]+=d.get("rate_limit_pause") or 0
for run,(n,t,s,p) in sorted(agg.items()):
    print(f"{run:50} calls={n:3} tokens={t:7.0f} llm={s:6.1f}s wait={p:6.1f}s")'
```

On top of the log, the throttler enforces the RPD/TPM limits **per model** (limit
resolution: `GEMINI_RPD_<MODEL>` / `GEMINI_TPM_<MODEL>` env > global `RPD_LIMIT` /
`TPM_LIMIT` from the env file > baked default):

- warn on stderr at **80 % of that model's daily request limit**,
- **stops the run** (clear exception, no more 429-spam) when a model's daily request
  limit is crossed — other models' budgets are unaffected, only the exhausted one halts,
- warns when that model's tokens in the current minute exceed its `TPM` limit.

Notes: MetaGPT's own `$` cost figures from `CostManager` show `$0.00` for current
Gemini models (its price table only knows 1.x models) — token counts are still
tracked there and here; spend in dollars is visible in Google AI Studio. The setup
writes `stream: false` into `config2.yaml` on purpose: MetaGPT defaults to
`stream: true`, and a streamed response carries no usage data — those calls are
throttled but never land in this log (this is exactly why the 2026-12-04 run has no
records). If you re-enable streaming, expect an empty log.

## Run

```bash
source .venv/bin/activate
metagpt "Vytvoř jednoduchou CLI kalkulačku v Pythonu" --n-round 2
```

- Generated projects land in `./workspace/`
- `--n-round` controls how many agent rounds run — each round costs several LLM calls
- Throttle is automatic: parallel role calls are serialized with a minimal gap;
  HTTP 429 responses trigger wait-and-retry (respects `Retry-After`, up to 8 attempts)

## Role-based model routing (`run_team.py`)

`metagpt` CLI runs the fixed software-company team on a single model. To give
different roles different models (and different RPM budgets), use:

```bash
.venv/bin/python run_team.py "Vytvoř jednoduchou CLI kalkulačku v Pythonu" --n-round 5
```

Role groups (configured in `metagpt_gemini.env`):

| Group | Roles | Key | Default |
|---|---|---|---|
| planning | ProductManager, Architect, ProjectManager, QaEngineer | `GEMINI_MODEL_PLANNING` | falls back to `GEMINI_MODEL` |
| code | Engineer (code generation, n_borg=5) | `GEMINI_MODEL_CODE` | falls back to `GEMINI_MODEL` |

Per-model RPM/RPD/TPM limits are applied automatically by the throttler — it picks
the gap by the model of each call, and tracks daily/minute token budgets per model:

| Key | Meaning |
|---|---|
| `RPM_LIMIT_PLANNING` | Requests/minute for the planning group's model (exported as `GEMINI_RPM_<MODEL>`) |
| `RPD_LIMIT_PLANNING` | Requests/**day** for the planning group's model (exported as `GEMINI_RPD_<MODEL>`) |
| `TPM_LIMIT_PLANNING` | Tokens/minute for the planning group's model (exported as `GEMINI_TPM_<MODEL>`) |
| `RPM_LIMIT_CODE` | RPM for the code group's model |
| `RPD_LIMIT_CODE` | RPD for the code group's model |
| `TPM_LIMIT_CODE` | TPM for the code group's model |

Other flags: `--n-round N`, `--investment X`, `--no-tests` (drop the QaEngineer),
`--dry-run` (print the role→model mapping, `run_id` and exit — no LLM calls, good for
checking the config), `--run-id ID` (custom usage-log identifier; default is
`<slug-of-the-idea>-<timestamp>`). Any per-model limit can also be overridden without
the env file, e.g.
`GEMINI_RPM_GEMINI_3_5_FLASH=10 GEMINI_RPD_GEMINI_3_5_FLASH=50 python run_team.py ...`
(model name → uppercase, non-alphanumeric → `_`).

Note: plain `metagpt` CLI runs use a single model (`GEMINI_MODEL`) with the global
`RPM_LIMIT` / `RPD_LIMIT` / `TPM_LIMIT` — per-model limits only apply via
`run_team.py` (or by exporting the `GEMINI_<LIMIT>_<MODEL>` variables yourself).

## Throttle control

The throttle reads `RPM_LIMIT` from `metagpt_gemini.env` at setup time (a gap of
`60 / RPM_LIMIT` seconds between LLM calls). Per-run overrides need no edit:

```bash
GEMINI_RPM=10 metagpt "..." --n-round 2   # override for one run
GEMINI_RPM=0  metagpt "..."               # disable for one run
```

To change limits permanently, edit `RPM_LIMIT` (and `RPD_LIMIT`, `TPM_LIMIT`) in
`metagpt_gemini.env`, then rerun the setup script. With `run_team.py`, use the
per-group keys (`RPM_LIMIT_PLANNING` / `RPM_LIMIT_CODE`, etc.).

⚠️ **Daily quota (`RPD_LIMIT`, per model) cannot be throttled around.**
One `--n-round N` run makes roughly 5–15 LLM calls. With a tiny daily limit (e.g. 20
for the flash planning group) you get only 1–2 runs a day regardless of RPM
throttling — the throttler stops the run as soon as a model's RPD is crossed. Active
development on free tier wants a higher-RPD model tier or a pay-as-you-go key.

## Update

```bash
bash setup_metagpt_gemini.sh
```

Rerunning is safe and incremental: installed pieces are skipped, changed config is
re-applied, an already-patched launcher is not patched twice. Typical scenarios:

| You changed… | Do this |
|---|---|
| `GEMINI_MODEL` / key / limits in `metagpt_gemini.env` | `bash setup_metagpt_gemini.sh` |
| Nothing, MetaGPT released a new version | `pip install -U metagpt` **inside the venv** — note: the new version's dependency pins may bring back all the install problems listed under *Troubleshooting*; the pinned-fallback in the script is version-agnostic (reads the new pin list itself), so a full clean reinstall is the safe route: `rm -rf .venv && bash setup_metagpt_gemini.sh` |
| Switched Python minor version system-wide | just rerun the script — it recreates the venv if the Python inside is unsupported |

## Clean reinstall / repair

```bash
rm -rf .venv
bash setup_metagpt_gemini.sh
```

Verified full clean-room rebuild: deletes `.venv`, everything gets recreated and
validated end to end (installer → config → throttle → live API check) without any
manual steps.

## Replicate on another machine

1. Copy from the repo (git): `setup_metagpt_gemini.sh`, `gemini_throttle.py`,
   `.gitignore`, and `metagpt_gemini.env.example`
2. `cp metagpt_gemini.env.example metagpt_gemini.env` and fill in your key and limits
   (never commit the filled file — it's git-ignored for a reason)
3. Ensure a supported Python (3.9–3.11)
4. `bash setup_metagpt_gemini.sh`

Everything else (venv location, config paths, throttle defaults) derives from the env
file; example values are `VENV="$SCRIPT_DIR/.venv"` (project-local) and
`CFG_DIR="$HOME/.metagpt"` — without them the script falls back to
`$HOME/.venvs/metagpt` and `$HOME/.metagpt`.

## Troubleshooting

Errors are exactly the ones this setup has already hit and handles:

| Error | Meaning | Resolution |
|---|---|---|
| `404 ... model is no longer available to new users` | The model name in `metagpt_gemini.env` was retired by Google (e.g. `gemini-2.5-flash`) | Pick the model Google recommends in the message (or list `curl -s -H "Authorization: Bearer $KEY" "$GEM_BASE/models"`) and set `GEMINI_MODEL` |
| `401 UNAUTHENTICATED` / `API key not valid` | The key is a short-lived `AQ.…` token and expired, or is copied wrong | Create a permanent key at https://aistudio.google.com/apikey (`AIza…`) and rerun |
| `429 RATE_LIMIT / RESOURCE_EXHAUSTED` | Daily (`RPD`) or per-minute quota exhausted; the throttle covers RPM only | Wait (daily quotas reset at midnight Pacific) or raise the tier |
| `resolution-too-deep` from pip | Known pip limit with MetaGPT's dependency graph | Fixed by the script's chunked install; if you pip-install manually, install pins a few at a time |
| `Failed to build 'pandas' ... pkg_resources` | Old MetaGPT pins try to build ancient pandas on a fresh resolver | Expected on macOS arm64 — the script's fallback path bypasses it |
| `No module named 'zhipuai.types'` | MetaGPT needs `zhipuai==2.x`; loose installs pull 1.x | Fixed by the script's pinned fallback |
| `Argument 'proxies'` in httpx | `openai 1.x` is incompatible with `httpx>=0.28` | Fixed by the `httpx==0.27.2` pin |
| `Secondary flag is not valid for non-boolean flag` | `typer 0.9.0` broken with `click>=8.2` | Fixed by the `click==8.1.8` pin |
| `dataclass() got an unexpected keyword 'slots'` | PyPI `dataclasses==0.6` backport shadowing the stdlib on py3.10+ | Fixed; the script uninstalls it automatically |
| `metagpt: permission denied` | Launcher lost its exec bit (should not happen anymore) | `chmod 755 .venv/bin/metagpt` |
| Nothing in `~/.metagpt/gemini_usage.jsonl` after a run | The config had `stream: true` (MetaGPT's default) — streamed responses carry no usage data | Setup now writes `stream: false`; rerun `bash setup_metagpt_gemini.sh` and check `grep stream ~/.metagpt/config2.yaml` |

If the API key/model check fails, the script prints the server's verbatim error
message and stops — read it first, it names the actual cause.

## Security notes

- `metagpt_gemini.env` and `~/.metagpt/config2.yaml` contain your API key in plaintext;
  the script sets both to `chmod 600`. Don't commit `metagpt_gemini.env` to any repo.
- If a key was ever shared or exposed (chat, screenshot, repo), rotate it in
  [AI Studio](https://aistudio.google.com/apikey) — one click, no downtime.
