"""Transparent RPM throttle pro MetaGPT + Gemini free tier.

Zabalí create() na async chat.completions tak, aby:
  1) mezi requesty byla vzdálenost aspoň 60/RPM sekund,
  2) při 429 (RateLimitError) se čekalo podle Retry-After / exponentiálního
     backoffu a sloty se posunuly, ať se limit hned znovu nevyčerpá.

Aktivuje se naimportováním (viz launcher v .venv/bin/metagpt). RPM lze přebít
proměnnou GEMINI_RPM (0 = vypnout).
"""
import asyncio
import inspect
import os
import time

import openai

# Defaultní RPM se při instalaci propíše setup skriptem (úroveň free tieru)
DEFAULT_RPM = __DEFAULT_RPM__

_lock = asyncio.Lock()
_next_slot = 0.0


def _rpm() -> float:
    try:
        v = float(os.environ.get("GEMINI_RPM", DEFAULT_RPM))
    except (TypeError, ValueError):
        v = DEFAULT_RPM
    return v


def _gap() -> float:
    r = _rpm()
    return 60.0 / r if r > 0 else 0.0


def _wrap(target):
    async def _throttled(self, *args, **kwargs):
        global _next_slot
        gap = _gap()
        if gap <= 0:
            return await target(self, *args, **kwargs)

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
                return await target(self, *args, **kwargs)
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
