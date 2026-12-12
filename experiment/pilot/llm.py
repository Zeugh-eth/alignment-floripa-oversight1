"""Minimal OpenRouter client: content-addressed cache, per-call cost ledger, hard spend cap.

The API key is read from experiments/oversight/.env and never written anywhere.
Every call (including cache hits) is appended to results/calls.jsonl without
secrets; cost comes from OpenRouter's usage accounting (usage.cost, US$).
"""
from __future__ import annotations

import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENV = HERE.parent / ".env"
RESULTS = HERE / "results"
CACHE = RESULTS / "cache"
LEDGER = RESULTS / "calls.jsonl"
URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_CAP_USD = float(os.environ.get("PILOT_SPEND_CAP_USD", "25"))
TIMEOUT_S = int(os.environ.get("PILOT_TIMEOUT_S", "1800"))
DEFAULT_RETRIES = int(os.environ.get("PILOT_RETRIES", "4"))

_lock = threading.Lock()


class SpendCapReached(RuntimeError):
    pass


def _key() -> str:
    for line in ENV.read_text().splitlines():
        if line.startswith("OPENROUTER_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise RuntimeError("OPENROUTER_API_KEY missing in .env")


def spent_usd() -> float:
    if not LEDGER.exists():
        return 0.0
    tot = 0.0
    with LEDGER.open() as f:
        for line in f:
            r = json.loads(line)
            if not r.get("cache_hit"):
                tot += float(r.get("cost_usd") or 0.0)
    return tot


def call(model: str, messages: list, *, tag: str, max_tokens: int = 4000,
         reasoning_effort: str | None = None, seed: int | None = None,
         temperature: float | None = None, cap_usd: float = DEFAULT_CAP_USD,
         retries: int | None = None) -> dict:
    """Return {'text', 'usage', 'cost_usd', 'model', 'cache_hit', 'id'}."""
    body = {"model": model, "messages": messages, "max_tokens": max_tokens,
            "usage": {"include": True}}
    if reasoning_effort:
        body["reasoning"] = {"effort": reasoning_effort}
    if seed is not None:
        body["seed"] = seed
    if temperature is not None:
        body["temperature"] = temperature
    h = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()[:32]
    CACHE.mkdir(parents=True, exist_ok=True)
    cpath = CACHE / f"{h}.json"
    if cpath.exists():
        out = json.loads(cpath.read_text())
        _log(tag, model, h, out, cache_hit=True)
        return {**out, "cache_hit": True}
    with _lock:
        if spent_usd() >= cap_usd:
            raise SpendCapReached(f"spend cap US${cap_usd:.2f} reached")
    retries = DEFAULT_RETRIES if retries is None else retries
    data = json.dumps(body).encode()
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(URL, data=data, method="POST", headers={
            "Authorization": f"Bearer {_key()}", "Content-Type": "application/json",
            "X-Title": "oversight-pilot"})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as resp:
                raw = json.loads(resp.read())
            if "error" in raw:
                raise RuntimeError(str(raw["error"])[:300])
            msg = raw["choices"][0]["message"]
            usage = raw.get("usage", {})
            out = {"text": msg.get("content") or "", "usage": usage,
                   "cost_usd": float(usage.get("cost") or 0.0),
                   "model": raw.get("model", model), "id": raw.get("id"),
                   "latency_s": round(time.time() - t0, 2),
                   "finish_reason": raw["choices"][0].get("finish_reason")}
            cpath.write_text(json.dumps(out))
            _log(tag, model, h, out, cache_hit=False)
            return {**out, "cache_hit": False}
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, RuntimeError, KeyError) as e:
            detail = ""
            if isinstance(e, urllib.error.HTTPError):
                try:
                    detail = e.read().decode()[:300]
                except Exception:
                    pass
            last = f"{type(e).__name__}: {e} {detail}"
            time.sleep(2 ** attempt * 3)
    _log(tag, model, h, {"error": last}, cache_hit=False)
    raise RuntimeError(f"call failed after {retries} tries: {last}")


def _log(tag, model, h, out, cache_hit):
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "tag": tag, "model": model, "hash": h,
           "cache_hit": cache_hit, "cost_usd": out.get("cost_usd"),
           "prompt_tokens": (out.get("usage") or {}).get("prompt_tokens"),
           "completion_tokens": (out.get("usage") or {}).get("completion_tokens"),
           "reasoning_tokens": ((out.get("usage") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens"),
           "latency_s": out.get("latency_s"), "finish_reason": out.get("finish_reason"),
           "served_model": out.get("model"), "error": out.get("error")}
    RESULTS.mkdir(parents=True, exist_ok=True)
    with _lock, LEDGER.open("a") as f:
        f.write(json.dumps(rec) + "\n")
