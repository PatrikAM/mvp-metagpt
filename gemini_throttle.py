"""Transparent RPM throttle + usage log pro MetaGPT + Gemini free tier.

Zabalí create() na async chat.completions tak, aby:
  1) mezi requesty byla vzdálenost aspoň 60/RPM sekund,
  2) při 429 (RateLimitError) se čekalo podle Retry-After / exponentiálního
     backoffu a sloty se posunuly, ať se limit hned znovu nevyčerpá,
  3) každé NTĚLOVÉ volání (streamované volání usage nemá) se zapisuje do
     JSONL usage logu a počítá do denních/minutových statistik — s varováním
     při blížení se k limitům (RPD, TPM) a zastavením při jejich překročení.

Aktivuje se naimportováním (viz launcher v .venv/bin/metagpt). Přebíratelné
proměnné prostředí: GEMINI_RPM (0 = vypne throttle), GEMINI_RPD, GEMINI_TPM,
GEMINI_USAGE_LOG (cesta k usage logu).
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

def _usage_log_path() -> str:
    return os.environ.get(
        "GEMINI_USAGE_LOG",
        os.path.join(os.path.expanduser("~"), ".metagpt", "gemini_usage.jsonl"),
    )


def _today() -> str:
    return _dt.date.today().isoformat()


def _warn(msg: str) -> None:
    print(f"[gemini_throttle] {msg}", file=sys.stderr, flush=True)


class _Usage:
    """Denní a minutové počty načtené z usage logu (přetrvávají mezi běhy)."""

    def __init__(self):
        self.day = _today()
        self.rpd = 0          # požadavky dnes
        self.tokens_today = 0
        self.minute = 0       # (epoch_min, tokens) okénko pro TPM
        self.minute_tokens = 0
        self.rpd_warned_80 = False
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
                        self.rpd += 1
                        self.tokens_today += int(rec.get("total_tokens") or 0)
        except FileNotFoundError:
            pass
        except OSError:
            pass

    def record(self, model, prompt_tokens, completion_tokens) -> None:
        now = time.time()
        epoch_min = int(now // 60)
        if epoch_min != self.minute:
            self.minute, self.minute_tokens = epoch_min, 0
        self.minute_tokens += int(prompt_tokens) + int(completion_tokens)
        self.rpd += 1
        self.tokens_today += int(prompt_tokens) + int(completion_tokens)

        rec = {
            "date": self.day,
            "ts": _dt.datetime.now().isoformat(timespec="seconds"),
            "model": model,
            "prompt_tokens": int(prompt_tokens),
            "completion_tokens": int(completion_tokens),
            "total_tokens": int(prompt_tokens) + int(completion_tokens),
            "requests_today": self.rpd,
            "tokens_today": self.tokens_today,
        }
        try:
            with open(_usage_log_path(), "a", encoding="utf-8") as f:
                f.write(json.dumps(rec) + "\n")
        except OSError:
            pass

        # varování / zastavení dle limitů
        rpd = _num("GEMINI_RPD", DEFAULT_RPD)
        tpm = _num("GEMINI_TPM", DEFAULT_TPM)
        if rpd > 0:
            if not self.rpd_warned_80 and self.rpd >= 0.8 * rpd:
                self.rpd_warned_80 = True
                _warn(f"Blíží se dennímu limitu: {self.rpd}/{int(rpd)} requestů dnes.")
            if self.rpd >= rpd:
                raise RuntimeError(
                    f"[gemini_throttle] Denní limit {int(rpd)} requestů vyčerpán "
                    f"({self.rpd} dnes). Daily quota reset je o půlnoci Pacific. "
                    "Běh zastaven, ať se neplýtvá dalšími voláními na 429."
                )
        if tpm > 0 and self.minute_tokens > tpm:
            _warn(f"Tokeny za minutu ({self.minute_tokens}) překročily TPM limit {int(tpm)}.")


_usage = _Usage()


def _record_response(rsp):
    usage = getattr(rsp, "usage", None)
    if usage is None:
        return  # stream / staré SDK bez usage
    model = getattr(rsp, "model", None) or "unknown"
    _usage.record(
        model,
        getattr(usage, "prompt_tokens", 0) or 0,
        getattr(usage, "completion_tokens", 0) or 0,
    )


# ---------- samotné zabalení create() ----------

def _wrap(target):
    async def _throttled(self, *args, **kwargs):
        global _next_slot
        model = kwargs.get("model")
        gap = _gap_for(model)
        if gap <= 0:
            rsp = await target(self, *args, **kwargs)
            _record_response(rsp)
            return rsp

        last_exc = None
        for attempt in range(8):
            # zařadit se do fronty a rezervovat si další slot
            async with _lock:
                now = time.monotonic()
                wait = max(0.0, _next_slot - now)
                _next_slot = now + wait + gap
            if wait > 0:
                await asyncio.sleep(wait)
            try:
                rsp = await target(self, *args, **kwargs)
                _record_response(rsp)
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
                await asyncio.sleep(penalty)
        raise last_exc

    _throttled.__wrapped__ = target
    return _throttled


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
