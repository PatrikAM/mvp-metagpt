"""Transparent RPM throttle + usage log pro MetaGPT + Gemini free tier.

Zabalí create() na async chat.completions tak, aby:
  1) mezi requesty byla vzdálenost aspoň 60/RPM sekund,
  2) při 429 (RateLimitError) se čekalo podle Retry-After / exponentiálního
     backoffu a sloty se posunuly, ať se limit hned znovu nevyčerpá,
  3) každé NTĚLOVÉ volání (streamované volání usage nemá) se zapisuje do
     JSONL usage logu a počítá do denních/minutových statistik — s varováním
     při blížení se k limitům (RPD, TPM) a zastavením při jejich překročení.
     Každý záznam nese run_id (env GEMINI_RUN_ID, nastavuje run_team.py),
     runtime (doba samotného volání) a rate_limit_pause/pauses (čekání
     na throttle slot a 429 backoff).

Aktivuje se naimportováním (viz launcher v .venv/bin/metagpt). Přebíratelné
proměnné prostředí: GEMINI_RPM (0 = vypne throttle), GEMINI_RPD, GEMINI_TPM,
GEMINI_USAGE_LOG (cesta k usage logu), GEMINI_RUN_ID (identifikátor běhu).
Defaultní limity (RPM/RPD/TPM) se při instalaci propíšou setup skriptem
z metagpt_gemini.env.
"""
import asyncio
import datetime as _dt
import json
import os
import sys
import time

import openai

# Defaultní limity propíše setup skriptem z metagpt_gemini.env
DEFAULT_RPM = __DEFAULT_RPM__
DEFAULT_RPD = __RPD_LIMIT__
DEFAULT_TPM = __TPM_LIMIT__

_lock = asyncio.Lock()
_next_slot = 0.0

# ---------- posuvné okénko RPM (přetrvává i mezi běhy přes stavový soubor) ----------

def _state_path() -> str:
    return os.environ.get(
        "GEMINI_THROTTLE_STATE",
        os.path.join(os.path.expanduser("~"), ".metagpt", "gemini_throttle_state.json"),
    )


def _rpm_margin() -> float:
    """Bezpečnostní rezerva RPM limitu (default 0.8 = jedeme na 80 % limitu),
    ať nekrajujeme přesně na hraně, kde nás Google hned pošle do 429."""
    try:
        return float(os.environ.get("GEMINI_RPM_MARGIN", "0.8"))
    except ValueError:
        return 0.8


def _load_starts() -> dict:
    try:
        with open(_state_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("starts", {}) if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_starts(starts: dict) -> None:
    try:
        os.makedirs(os.path.dirname(_state_path()), exist_ok=True)
        with open(_state_path(), "w", encoding="utf-8") as f:
            json.dump({"starts": starts}, f)
    except OSError:
        pass


# model → [wall-clock časy zahájení requestů za posledních ~60 s]
# Načtené ze souboru: i po restartu procesu respektuje okénko, které Google
# stále pamatuje (jinak nový běh ihned vystřelí dávku a dostane 429).
_starts = {m: [t for t in ts if time.time() - t < 300]
           for m, ts in _load_starts().items()}


def _num(name_env: str, default) -> float:
    try:
        return float(os.environ.get(name_env, default))
    except (TypeError, ValueError):
        return float(default)


def _rpm() -> float:
    return _num("GEMINI_RPM", DEFAULT_RPM)


def _rpm_for_model(model) -> float:
    """RPM pro konkrétní model. Přebítelné přes GEMINI_RPM_<MODEL>:
    GEMINI_RPM_GEMINI_3_5_FLASH=5 GEMINI_RPM_GEMINI_3_5_FLASH_LITE=15
    (model → velká písmena, nealnum znaky podtržítkem). Bez per-model
    přepínače platí globální GEMINI_RPM / DEFAULT_RPM."""
    if not model:
        return _rpm()
    norm = "".join(ch if ch.isalnum() else "_" for ch in str(model).upper()).strip("_")
    key = f"GEMINI_RPM_{norm}"
    if key in os.environ:
        return _num(key, DEFAULT_RPM)
    return _rpm()


def _gap_for(model) -> float:
    r = _rpm_for_model(model)
    return 60.0 / r if r > 0 else 0.0


# ---------- usage accounting ----------

def _norm_model(model) -> str:
    """model → klíč pro env proměnné: GEMINI-3.5-flash → GEMINI_3_5_FLASH"""
    return "".join(ch if ch.isalnum() else "_" for ch in str(model).upper()).strip("_")


def _limit(env_global: str, model, prefix: str, default) -> float:
    """Limit pro model: GEMINI_<PREFIX>_<MODEL> > <env_global> > default."""
    if model:
        per_model = os.environ.get(f"GEMINI_{prefix}_{_norm_model(model)}")
        if per_model is not None:
            try:
                return float(per_model)
            except ValueError:
                pass
    return _num(env_global, default)


def _usage_log_path() -> str:
    return os.environ.get(
        "GEMINI_USAGE_LOG",
        os.path.join(os.path.expanduser("~"), ".metagpt", "gemini_usage.jsonl"),
    )


def _run_id() -> str:
    """Identifikátor běhu/projektu do usage logu (GEMINI_RUN_ID)."""
    return os.environ.get("GEMINI_RUN_ID", "")


def _today() -> str:
    return _dt.date.today().isoformat()


def _warn(msg: str) -> None:
    print(f"[gemini_throttle] {msg}", file=sys.stderr, flush=True)


class _Usage:
    """Denní a minutové počty PER MODEL, načtené z usage logu (přetrvávají mezi běhy)."""

    def __init__(self):
        self.day = _today()
        self.rpd = {}            # model → požadavky dnes
        self.tokens_today = {}   # model → tokeny dnes
        self.minute = {}         # model → epoch_min okénka
        self.minute_tokens = {}  # model → tokeny v aktuální minutě
        self.rpd_warned_80 = set()
        self._load_today()

    def _load_today(self):
        try:
            with open(_usage_log_path(), "r", encoding="utf-8") as f:
                for line in f:
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        continue
                    if rec.get("date") == self.day:
                        m = rec.get("model") or "unknown"
                        self.rpd[m] = self.rpd.get(m, 0) + 1
                        self.tokens_today[m] = self.tokens_today.get(m, 0) + int(rec.get("total_tokens") or 0)
        except FileNotFoundError:
            pass
        except OSError:
            pass

    def record(self, model, prompt_tokens, completion_tokens,
               runtime=None, pause=0.0, pauses=0) -> None:
        model = model or "unknown"
        now = time.time()
        epoch_min = int(now // 60)
        if self.minute.get(model) != epoch_min:
            self.minute[model], self.minute_tokens[model] = epoch_min, 0
        self.minute_tokens[model] += int(prompt_tokens) + int(completion_tokens)
        self.rpd[model] = self.rpd.get(model, 0) + 1
        self.tokens_today[model] = self.tokens_today.get(model, 0) + int(prompt_tokens) + int(completion_tokens)

        rec = {
            "date": self.day,
            "ts": _dt.datetime.now().isoformat(timespec="seconds"),
            "run_id": _run_id(),
            "model": model,
            "prompt_tokens": int(prompt_tokens),
            "completion_tokens": int(completion_tokens),
            "total_tokens": int(prompt_tokens) + int(completion_tokens),
            "runtime": round(float(runtime), 3) if runtime is not None else None,
            "rate_limit_pause": round(float(pause), 3),
            "rate_limit_pauses": int(pauses),
            "requests_today": self.rpd[model],
            "tokens_today": self.tokens_today[model],
        }
        try:
            with open(_usage_log_path(), "a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
        except OSError:
            pass

        # varování / zastavení dle limitů (per model; GEMINI_RPD_<MODEL> > GEMINI_RPD > default)
        rpd = _limit("GEMINI_RPD", model, "RPD", DEFAULT_RPD)
        tpm = _limit("GEMINI_TPM", model, "TPM", DEFAULT_TPM)
        if rpd > 0:
            if model not in self.rpd_warned_80 and self.rpd[model] >= 0.8 * rpd:
                self.rpd_warned_80.add(model)
                _warn(f"Model {model} se blíží dennímu limitu: {self.rpd[model]}/{int(rpd)} requestů dnes.")
            if self.rpd[model] >= rpd:
                raise RuntimeError(
                    f"[gemini_throttle] Model {model}: denní limit {int(rpd)} requestů vyčerpán "
                    f"({self.rpd[model]} dnes). Daily quota reset je o půlnoci Pacific. "
                    "Běh zastaven, ať se neplýtvá dalšími voláními na 429."
                )
        if tpm > 0 and self.minute_tokens[model] > tpm:
            _warn(f"Model {model}: tokeny za minutu ({self.minute_tokens[model]}) překročily TPM limit {int(tpm)}.")


_usage = _Usage()


def _record_response(rsp, runtime=None, pause=0.0, pauses=0):
    usage = getattr(rsp, "usage", None)
    if usage is None:
        return  # stream / staré SDK bez usage
    model = getattr(rsp, "model", None) or "unknown"
    _usage.record(
        model,
        getattr(usage, "prompt_tokens", 0) or 0,
        getattr(usage, "completion_tokens", 0) or 0,
        runtime=runtime,
        pause=pause,
        pauses=pauses,
    )


# ---------- samotné zabalení create() ----------

def _wrap(target):
    async def _throttled(self, *args, **kwargs):
        global _next_slot
        model = kwargs.get("model")
        gap = _gap_for(model)
        if gap <= 0:
            t0 = time.monotonic()
            rsp = await target(self, *args, **kwargs)
            _record_response(rsp, runtime=time.monotonic() - t0)
            return rsp

        last_exc = None
        pause_total = 0.0   # celkové čekání kvůli throttle slotům + 429 backoffu
        n_pauses = 0        # počet čekání > 0
        for attempt in range(8):
            # zařadit se do fronty: kombinace minimální mezery mezi requesty
            # (_next_slot) a posuvného 60 s okénka s rezervou (_window_wait).
            async with _lock:
                now = time.monotonic()
                now_wall = time.time()
                wait = max(0.0, _next_slot - now, _window_wait(model, now_wall))
                _next_slot = now + wait + gap
                _record_start(model, now_wall + wait)
            if wait > 0:
                pause_total += wait
                n_pauses += 1
                await asyncio.sleep(wait)
            try:
                t0 = time.monotonic()
                rsp = await target(self, *args, **kwargs)
                _record_response(rsp, runtime=time.monotonic() - t0,
                                 pause=pause_total, pauses=n_pauses)
                return rsp
            except openai.RateLimitError as exc:
                last_exc = exc
                retry_after = None
                try:
                    ra = exc.response.headers.get("retry-after")
                    retry_after = float(ra) if ra else None
                except Exception:
                    pass
                penalty = retry_after if retry_after is not None else min(60.0, 2.0 ** attempt)
                # posunout celý plán, ať se 429 neopakuje ihned
                async with _lock:
                    _next_slot = max(_next_slot, time.monotonic() + penalty)
                pause_total += penalty
                n_pauses += 1
                await asyncio.sleep(penalty)
            except (openai.InternalServerError, openai.APIConnectionError) as exc:
                # 500/502/503/529 "high demand" a síťové chyby: stejná ochrana
                # jako u 429 — backoff a posun slotů, jinak běh spadne uprostřed
                # zápisu kódu a MetaGPT zůstane s rozbitou kódovou základnou.
                last_exc = exc
                penalty = min(90.0, 4.0 * (2 ** attempt))
                async with _lock:
                    _next_slot = max(_next_slot, time.monotonic() + penalty)
                pause_total += penalty
                n_pauses += 1
                _warn(f"Model {model}: serverová chyba ({getattr(exc, 'status_code', 'conn')}), "
                      f"opakuji za {penalty:.0f} s (pokus {attempt + 1}/8).")
                await asyncio.sleep(penalty)
        raise last_exc

    _throttled.__wrapped__ = target
    return _throttled


def _window_wait(model: str, now: float) -> float:
    """Kolik sekund počkat, aby počet requestů modelu v posuvném 60 s okénku
    nepřesáhl allow = floor(RPM * margin). Vrátí 0.0, pokud lze poslat hned.
    Volat pod _lock. Časy zahájení (i neúspěšných pokusů) se zapisují do
    _starts a persistují, takže limity drží i napříč restarty procesu."""
    rpm = _rpm_for_model(model)
    if rpm <= 0:
        return 0.0
    allow = max(1, int(rpm * _rpm_margin()))
    # lokální kopie v rámci okénka — _starts[model] nepřepisovat, historii
    # si drží _record_start (trim 300 s) kvůli persistenci mezi restarty
    starts = [t for t in _starts.get(model, []) if now - t < 60.0]
    if len(starts) < allow:
        return 0.0
    # Poslední povolený start v okénku: starts[-allow]. Nový request smíme
    # poslat nejdřív 60 s po něm (až vypadne z Google okénka).
    return max(0.0, starts[len(starts) - allow] + 60.0 - now)


def _record_start(model: str, at: float) -> None:
    _starts.setdefault(model, []).append(at)
    _starts[model] = [t for t in _starts[model] if at - t < 300.0]
    _save_starts(_starts)


def apply() -> None:
    """Zabalí create() každé async chat-completions třídy, kterou openai exportuje.

    Název třídy se během verzí openai mění (AsyncCompletions v 1.x,
    AsyncChatCompletions v novějších), proto bereme vše, co najdeme.
    """
    chat_mod = openai.resources.chat.completions
    for name in ("AsyncChatCompletions", "AsyncCompletions"):
        cls = getattr(chat_mod, name, None)
        if cls is None or getattr(cls, "_gemini_throttle_done", False):
            continue
        cls.create = _wrap(cls.create)
        cls._gemini_throttle_done = True


apply()
