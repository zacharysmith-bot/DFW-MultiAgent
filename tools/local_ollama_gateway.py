#!/usr/bin/env python3
"""OpenAI-compatible gateway in front of a local Ollama server.

The static lab stays free without this process. Run it only when you want the
optional AI evaluator to reach a model on your own machine:

    pip install -r requirements-gateway.txt
    ollama serve
    ollama pull qwen2.5:7b
    python tools/local_ollama_gateway.py

Then, in the lab's AI Evaluator drawer, set the base URL to
http://127.0.0.1:8787/v1 and the model to qwen2.5:7b. Leave the API key empty.

The gateway adds CORS for the browser, a per-IP rate limit, and the same Tier 3
check as the browser. Invalid model JSON is discarded before it is returned.
Bind to 127.0.0.1 unless you intentionally tunnel it (Tailscale or SSH).
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.error
import urllib.request

try:
    from tools.tier3_validator import screened_content
except ImportError:  # python tools/local_ollama_gateway.py
    from tier3_validator import screened_content


class RateLimiter:
    """Fixed window counter. `now` is seconds since the epoch."""

    def __init__(self, per_minute: int = 12):
        self.per_minute = max(1, int(per_minute))
        self.hits = {}

    def allow(self, key: str, now: float) -> bool:
        window = int(now // 60)
        current = self.hits.get(key)
        if not current or current[0] != window:
            self.hits[key] = [window, 1]
            return True
        if current[1] >= self.per_minute:
            return False
        current[1] += 1
        return True


def call_ollama(base: str, model: str, messages, timeout: int = 60) -> str:
    url = base.rstrip("/") + "/api/chat"
    payload = {"model": model, "messages": messages, "stream": False, "format": "json"}
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode())
    return ((data.get("message") or {}).get("content")) or ""


def create_app(ollama_base: str = "http://127.0.0.1:11434", per_minute: int = 12, forward=None):
    from fastapi import FastAPI, Request
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse

    app = FastAPI(title="Learning Intervention Lab local gateway", docs_url=None, redoc_url=None)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )
    limiter = RateLimiter(per_minute)
    upstream = forward or call_ollama

    @app.get("/health")
    def health():
        return {"ok": True, "upstream": ollama_base, "per_minute": per_minute}

    @app.post("/v1/chat/completions")
    async def completions(request: Request):
        client = request.client.host if request.client else "local"
        if not limiter.allow(client, time.time()):
            return JSONResponse({"error": "rate_limit"}, status_code=429)
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"error": "invalid_json"}, status_code=400)
        if not isinstance(body, dict):
            return JSONResponse({"error": "invalid_json"}, status_code=400)
        lil_context = body.get("lil_context") if isinstance(body.get("lil_context"), dict) else None
        messages = body.get("messages") if isinstance(body.get("messages"), list) else []
        model = body.get("model") or "qwen2.5"
        try:
            content = upstream(ollama_base, model, messages)
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            return JSONResponse({"error": "upstream_unreachable", "detail": str(exc)[:200]}, status_code=502)
        content, verdict = screened_content(content, lil_context)
        return {
            "id": "lil-local",
            "object": "chat.completion",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
            "lil_validation": {"ok": verdict.get("ok"), "reason": verdict.get("reason") or ""},
        }

    return app


def main():
    parser = argparse.ArgumentParser(description="Local Ollama gateway for the Learning Intervention Lab")
    parser.add_argument("--ollama", default="http://127.0.0.1:11434", help="Ollama base URL")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address. Keep the loopback default unless tunneling.")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--per-minute", type=int, default=12, help="Requests allowed per IP per minute")
    args = parser.parse_args()
    import uvicorn
    uvicorn.run(create_app(args.ollama, args.per_minute), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
