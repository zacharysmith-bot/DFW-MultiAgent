"""Chat client for an OpenAI-compatible server or Ollama's native /api/chat.

Stdlib only. The OpenAI-compatible route on Ollama ignores num_ctx. Native
/api/chat honors options.num_ctx and the think flag, which is what a
reasoning-on condition needs.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request


class ModelError(RuntimeError):
    pass


def ollama_chat_url(base_url: str) -> str:
    url = base_url.rstrip("/")
    if url.endswith("/v1"):
        url = url[:-3]
    return url + "/api/chat"


def openai_chat_url(base_url: str) -> str:
    return base_url.rstrip("/") + "/chat/completions"


def _empty_result(error: str, attempts: int, elapsed: int) -> dict:
    return {
        "content": "",
        "reasoning": "",
        "finish_reason": "",
        "truncated": False,
        "thinking_sent": None,
        "prompt_tokens": None,
        "completion_tokens": None,
        "latency_ms": elapsed,
        "attempts": attempts,
        "body": None,
        "error": error,
    }


def chat(base_url: str, model: str, messages: list, *, temperature: float = 0, seed: int = 7,
         timeout: float = 120, api_key: str = "", retries: int = 2, json_mode: bool = True,
         max_tokens: int | None = None, num_ctx: int | None = None, thinking=None,
         json_schema: dict | None = None, schema_name: str = "reply",
         transport: str = "openai") -> dict:
    """One completion. Retries timeouts and HTTP 429/5xx. Does not retry a finished body.

    ``thinking`` True, False, or None. None omits the switch. False sends
    reasoning_effort "none" on the OpenAI route and think false on native.
    ``transport`` is "openai" or "ollama".
    """
    if transport == "ollama":
        url = ollama_chat_url(base_url)
        payload = _ollama_payload(
            model, messages, temperature, seed, max_tokens, num_ctx, thinking, json_schema, json_mode,
        )
    else:
        url = openai_chat_url(base_url)
        payload = _openai_payload(
            model, messages, temperature, seed, max_tokens, num_ctx, thinking, json_schema, schema_name, json_mode,
        )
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
            parsed = interpret_body(body)
            parsed["latency_ms"] = int((time.perf_counter() - started) * 1000)
            parsed["attempts"] = attempt
            parsed["body"] = body
            parsed["error"] = ""
            parsed["thinking_sent"] = thinking
            return parsed
        except ModelError as error:
            elapsed = int((time.perf_counter() - started) * 1000)
            result = _empty_result("model_error", attempt, elapsed)
            result["thinking_sent"] = thinking
            result["error"] = error.__class__.__name__
            return result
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
    result = _empty_result(last_error or "request_failed", retries + 1, elapsed)
    result["thinking_sent"] = thinking
    return result


def _openai_payload(model, messages, temperature, seed, max_tokens, num_ctx, thinking, json_schema, schema_name, json_mode):
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "seed": seed,
        "stream": False,
    }
    if max_tokens:
        payload["max_tokens"] = int(max_tokens)
    options = {}
    if num_ctx:
        options["num_ctx"] = int(num_ctx)
    if max_tokens:
        options["num_predict"] = int(max_tokens)
    if options:
        payload["options"] = options
    if thinking is False:
        payload["reasoning_effort"] = "none"
        payload["think"] = False
    elif thinking is True:
        payload["think"] = True
    if json_schema:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": schema_name, "strict": True, "schema": json_schema},
        }
    elif json_mode:
        payload["response_format"] = {"type": "json_object"}
    return payload


def _ollama_payload(model, messages, temperature, seed, max_tokens, num_ctx, thinking, json_schema, json_mode):
    options = {"temperature": temperature, "seed": seed}
    if num_ctx:
        options["num_ctx"] = int(num_ctx)
    if max_tokens:
        options["num_predict"] = int(max_tokens)
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": options,
    }
    if thinking is False:
        payload["think"] = False
    elif thinking is True:
        payload["think"] = True
    if json_schema:
        payload["format"] = json_schema
    elif json_mode:
        payload["format"] = "json"
    return payload


def interpret_body(body: dict) -> dict:
    """Read an OpenAI chat.completion or an Ollama /api/chat body."""
    if not isinstance(body, dict):
        raise ModelError("response is not an object")
    if isinstance(body.get("choices"), list):
        return _from_openai(body)
    if isinstance(body.get("message"), dict) or "done_reason" in body:
        return _from_ollama(body)
    raise ModelError("response has no choices")


def _message_text(message: dict) -> tuple[str, str]:
    content = message.get("content")
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict) and isinstance(part.get("text"), str):
                parts.append(part["text"])
        content = "".join(parts)
    if content is None:
        content = ""
    if not isinstance(content, str):
        content = str(content)
    reasoning = message.get("reasoning") or message.get("reasoning_content") or message.get("thinking") or ""
    if not isinstance(reasoning, str):
        reasoning = str(reasoning)
    return content, reasoning


def _usage(body: dict) -> tuple:
    usage = body.get("usage") if isinstance(body.get("usage"), dict) else {}
    prompt = usage.get("prompt_tokens")
    completion = usage.get("completion_tokens")
    if prompt is None:
        prompt = body.get("prompt_eval_count")
    if completion is None:
        completion = body.get("eval_count")
    return prompt, completion


def _flag_truncation(content: str, reasoning: str, finish_reason: str) -> bool:
    if finish_reason in {"length", "max_tokens"}:
        return True
    if not content.strip() and reasoning.strip():
        return True
    return False


def _from_openai(body: dict) -> dict:
    choices = body.get("choices") or []
    if not choices:
        raise ModelError("response has no choices")
    choice = choices[0] if isinstance(choices[0], dict) else {}
    message = choice.get("message") if isinstance(choice.get("message"), dict) else {}
    content, reasoning = _message_text(message)
    finish = str(choice.get("finish_reason") or "")
    prompt, completion = _usage(body)
    return {
        "content": content,
        "reasoning": reasoning,
        "finish_reason": finish,
        "truncated": _flag_truncation(content, reasoning, finish),
        "prompt_tokens": prompt,
        "completion_tokens": completion,
    }


def _from_ollama(body: dict) -> dict:
    message = body.get("message") if isinstance(body.get("message"), dict) else {}
    content, reasoning = _message_text(message)
    finish = str(body.get("done_reason") or "")
    prompt, completion = _usage(body)
    return {
        "content": content,
        "reasoning": reasoning,
        "finish_reason": finish,
        "truncated": _flag_truncation(content, reasoning, finish),
        "prompt_tokens": prompt,
        "completion_tokens": completion,
    }


def api_key_from_env(name: str) -> str:
    if not name:
        return ""
    return os.environ.get(name, "")
