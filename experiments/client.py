"""OpenAI-compatible chat client using only the standard library."""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request


class ModelError(RuntimeError):
    pass


def chat(base_url: str, model: str, messages: list, *, temperature: float = 0, seed: int = 7,
         timeout: float = 120, api_key: str = "", retries: int = 2, json_mode: bool = True) -> dict:
    """POST /chat/completions. Returns content, latency_ms, attempts, and the raw body.

    Retries timeouts and HTTP 429/5xx. Does not retry a completed response.
    """
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "seed": seed,
        "stream": False,
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    data = json.dumps(payload).encode("utf-8")
    last_error = None
    started = time.perf_counter()
    for attempt in range(1, retries + 2):
        request = urllib.request.Request(url, data=data, method="POST")
        request.add_header("Content-Type", "application/json")
        request.add_header("Accept", "application/json")
        if api_key:
            request.add_header("Authorization", "Bearer " + api_key)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
            content = _content(body)
            elapsed = int((time.perf_counter() - started) * 1000)
            return {"content": content, "latency_ms": elapsed, "attempts": attempt, "body": body, "error": ""}
        except urllib.error.HTTPError as error:
            last_error = "http_" + str(error.code)
            if error.code not in {429, 500, 502, 503, 504} or attempt > retries:
                break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            last_error = error.__class__.__name__
            if attempt > retries:
                break
        time.sleep(min(2 ** (attempt - 1), 4))
    elapsed = int((time.perf_counter() - started) * 1000)
    return {"content": "", "latency_ms": elapsed, "attempts": retries + 1, "body": None, "error": last_error or "request_failed"}


def _content(body: dict) -> str:
    choices = body.get("choices") if isinstance(body, dict) else None
    if not choices:
        raise ModelError("response has no choices")
    message = choices[0].get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict) and isinstance(part.get("text"), str):
                parts.append(part["text"])
        return "".join(parts)
    raise ModelError("response content is empty")


def api_key_from_env(name: str) -> str:
    if not name:
        return ""
    return os.environ.get(name, "")
