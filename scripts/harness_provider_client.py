#!/usr/bin/env python3
"""IT Engine Lab — Real Multi-Protocol AI Provider HTTP Client (Pure Python 3 stdlib).

Executes real HTTP requests across decoupled provider protocols with:
  - strict URL validation (HTTPS, or HTTP loopback only)
  - zero secret exposure (API keys in headers only, never URL query strings; redaction on errors)
  - bounded retries (429 / 5xx / transient network errors only) & input/output budgets
  - deterministic fallback chain across providers
  - read-only local runtime probes (Ollama / LM Studio)

Depends only on `harness_adapters` and `harness_secrets` (zero circular imports).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

try:
    from harness_adapters import PROVIDER_ADAPTERS, VALID_TIERS, load_custom_adapters
    from harness_secrets import ALL_SECRET_PATTERNS
except ImportError:
    from .harness_adapters import PROVIDER_ADAPTERS, VALID_TIERS, load_custom_adapters
    from .harness_secrets import ALL_SECRET_PATTERNS


_LOOPBACK_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})
_DEFAULT_MAX_INPUT_CHARS = 120_000
_RECOVERABLE_ERROR_CODES: frozenset[str] = frozenset(
    {
        "missing_credentials",
        "rate_limit",
        "server_error",
        "timeout",
        "network_error",
        "unsupported_protocol",
        "auth_error",
    }
)


def sanitize_error_text(text: str, secret_values: list[str] | None = None) -> str:
    """Redact known secret values and high-confidence secret patterns from error strings."""
    out = str(text or "")
    for sv in secret_values or []:
        s = str(sv or "")
        if len(s) >= 6 and s in out:
            out = out.replace(s, "[REDACTED]")
    for entry in ALL_SECRET_PATTERNS:
        rx = entry[1] if isinstance(entry, tuple) and len(entry) >= 2 else None
        if rx is not None:
            try:
                out = rx.sub("[REDACTED]", out)
            except Exception:
                continue
    return out[:400]


def _validate_endpoint_url(url: str) -> tuple[bool, str]:
    """Allow https:// for any host, or http:// strictly for loopback hosts."""
    raw = str(url or "").strip()
    if not raw:
        return False, "Empty provider endpoint URL"
    try:
        parsed = urlsplit(raw)
    except ValueError:
        return False, "Malformed provider endpoint URL"
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()
    if not host:
        return False, "Missing hostname in provider endpoint URL"
    if scheme == "https":
        return True, ""
    if scheme == "http" and host in _LOOPBACK_HOSTS:
        return True, ""
    return False, f"Disallowed scheme/host '{scheme}://{host}' (HTTPS required outside loopback)"


def _lookup_provider_spec(provider_id: str, project_root: Path | None = None, custom_providers: list[dict[str, Any]] | None = None) -> dict[str, Any] | None:
    pid = str(provider_id or "").strip().lower()
    c_provs = custom_providers if custom_providers is not None else load_custom_adapters(project_root)["providers"]
    for sp in (*PROVIDER_ADAPTERS, *c_provs):
        if sp["id"] == pid:
            return sp
    return None


def _resolve_api_key(spec: dict[str, Any], env: dict[str, str]) -> tuple[str, list[str]]:
    env_vars = list(spec.get("env_vars") or [])
    key_candidates = [v for v in env_vars if any(tok in v for tok in ("KEY", "TOKEN"))]
    used_secrets: list[str] = []
    for vn in key_candidates:
        val = str(env.get(vn) or "").strip()
        if val:
            used_secrets.append(val)
            return val, used_secrets
    return "", used_secrets


def _sign_aws_sigv4(
    method: str,
    url: str,
    body_bytes: bytes,
    *,
    region: str,
    service: str,
    access_key: str,
    secret_key: str,
    session_token: str = "",
    now_dt: datetime | None = None,
) -> dict[str, str]:
    """Compute AWS Signature Version 4 headers using pure Python stdlib."""
    dt = (now_dt or datetime.now(timezone.utc)).astimezone(timezone.utc)
    amz_date = dt.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = dt.strftime("%Y%m%d")
    parsed = urlsplit(url)
    host = parsed.netloc
    canon_uri = quote(parsed.path or "/", safe="/-_.~")
    canon_query = parsed.query or ""
    payload_hash = hashlib.sha256(body_bytes).hexdigest()

    hdrs: dict[str, str] = {
        "content-type": "application/json",
        "host": host,
        "x-amz-content-sha256": payload_hash,
        "x-amz-date": amz_date,
    }
    if session_token:
        hdrs["x-amz-security-token"] = session_token
    signed_keys = sorted(hdrs.keys())
    canon_hdrs = "".join(f"{k}:{hdrs[k]}\n" for k in signed_keys)
    signed_hdrs = ";".join(signed_keys)
    canon_req = "\n".join([method.upper(), canon_uri, canon_query, canon_hdrs, signed_hdrs, payload_hash])
    scope = f"{date_stamp}/{region}/{service}/aws4_request"
    str_to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope, hashlib.sha256(canon_req.encode("utf-8")).hexdigest()])

    def _hmac(key: bytes, msg: str) -> bytes:
        return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

    k_date = _hmac(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _hmac(k_date, region)
    k_service = _hmac(k_region, service)
    k_signing = _hmac(k_service, "aws4_request")
    sig = hmac.new(k_signing, str_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    out = {
        "X-Amz-Date": amz_date,
        "X-Amz-Content-Sha256": payload_hash,
        "Authorization": f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, SignedHeaders={signed_hdrs}, Signature={sig}",
    }
    if session_token:
        out["X-Amz-Security-Token"] = session_token
    return out


def _build_request(
    spec: dict[str, Any],
    base_url: str,
    model_id: str,
    prompt: str,
    system_prompt: str,
    api_key: str,
    max_tokens: int,
    *,
    env: dict[str, str] | None = None,
) -> tuple[urllib.request.Request | None, str, str]:
    """Build a protocol-specific HTTP Request. Returns (req, error_code, error_msg)."""
    proto = str(spec.get("protocol") or "openai_chat")
    pid = str(spec.get("id") or "")
    base = base_url.rstrip("/")

    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if proto == "aws_converse":
        e = env or {}
        region = str(e.get("AWS_REGION") or e.get("AWS_DEFAULT_REGION") or "us-east-1").strip()
        access_key = str(e.get("AWS_ACCESS_KEY_ID") or "").strip()
        secret_key = str(e.get("AWS_SECRET_ACCESS_KEY") or "").strip()
        session_tok = str(e.get("AWS_SESSION_TOKEN") or "").strip()
        if not (access_key and secret_key):
            return None, "missing_credentials", "Missing AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY for AWS Bedrock SigV4"
        if "<region>" in base:
            base = base.replace("<region>", region)
        url = base if base.endswith("/converse") else f"{base}/model/{model_id}/converse"
        ok_url, url_err = _validate_endpoint_url(url)
        if not ok_url:
            return None, "invalid_url", url_err
        body: dict[str, Any] = {
            "messages": [{"role": "user", "content": [{"text": prompt}]}],
            "inferenceConfig": {"maxTokens": max_tokens},
        }
        if system_prompt:
            body["system"] = [{"text": system_prompt}]
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers.update(
            _sign_aws_sigv4(
                "POST",
                url,
                raw,
                region=region,
                service="bedrock",
                access_key=access_key,
                secret_key=secret_key,
                session_token=session_tok,
            )
        )
        return urllib.request.Request(url, data=raw, headers=headers, method="POST"), "", ""

    if proto == "openai_chat":
        url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
        if api_key:
            if pid == "azure_ai":
                headers["api-key"] = api_key
            else:
                headers["Authorization"] = f"Bearer {api_key}"
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        body: dict[str, Any] = {"model": model_id, "messages": messages, "max_tokens": max_tokens}
    elif proto == "anthropic_messages":
        url = base if base.endswith("/messages") else f"{base}/messages"
        headers["x-api-key"] = api_key
        headers["anthropic-version"] = "2023-06-01"
        body = {"model": model_id, "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}]}
        if system_prompt:
            body["system"] = system_prompt
    elif proto == "google_genai":
        url = f"{base}/models/{model_id}:generateContent"
        headers["x-goog-api-key"] = api_key
        body = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": max_tokens},
        }
        if system_prompt:
            body["systemInstruction"] = {"parts": [{"text": system_prompt}]}
    elif proto == "ollama_api":
        url = base if base.endswith("/api/chat") else f"{base}/api/chat"
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        body = {"model": model_id, "messages": messages, "stream": False, "options": {"num_predict": max_tokens}}
    else:
        return None, "unsupported_protocol", f"Unsupported provider protocol '{proto}'"

    ok_url, url_err = _validate_endpoint_url(url)
    if not ok_url:
        return None, "invalid_url", url_err

    raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
    return urllib.request.Request(url, data=raw, headers=headers, method="POST"), "", ""


def _parse_response(proto: str, data: dict[str, Any]) -> tuple[str, dict[str, int]]:
    if proto == "openai_chat":
        choices = data.get("choices") or []
        msg = (choices[0].get("message") or {}) if choices and isinstance(choices[0], dict) else {}
        text = str(msg.get("content") or "")
        u = data.get("usage") or {}
        usage = {
            "input_tokens": int(u.get("prompt_tokens") or 0),
            "output_tokens": int(u.get("completion_tokens") or 0),
        }
        return text, usage
    if proto == "anthropic_messages":
        blocks = data.get("content") or []
        text = "".join(str(b.get("text") or "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
        u = data.get("usage") or {}
        usage = {
            "input_tokens": int(u.get("input_tokens") or 0),
            "output_tokens": int(u.get("output_tokens") or 0),
        }
        return text, usage
    if proto == "google_genai":
        cands = data.get("candidates") or []
        parts = ((cands[0].get("content") or {}).get("parts") or []) if cands and isinstance(cands[0], dict) else []
        text = "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict))
        u = data.get("usageMetadata") or {}
        usage = {
            "input_tokens": int(u.get("promptTokenCount") or 0),
            "output_tokens": int(u.get("candidatesTokenCount") or 0),
        }
        return text, usage
    if proto == "ollama_api":
        msg = data.get("message") or {}
        text = str(msg.get("content") or "")
        usage = {
            "input_tokens": int(data.get("prompt_eval_count") or 0),
            "output_tokens": int(data.get("eval_count") or 0),
        }
        return text, usage
    if proto == "aws_converse":
        msg = ((data.get("output") or {}).get("message") or {}) if isinstance(data.get("output"), dict) else {}
        blocks = msg.get("content") or []
        text = "".join(str(b.get("text") or "") for b in blocks if isinstance(b, dict) and "text" in b)
        u = data.get("usage") or {}
        usage = {
            "input_tokens": int(u.get("inputTokens") or 0),
            "output_tokens": int(u.get("outputTokens") or 0),
        }
        return text, usage
    return "", {"input_tokens": 0, "output_tokens": 0}


def invoke_provider(
    provider_id: str,
    prompt: str,
    *,
    tier: str = "T1",
    model: str = "",
    system_prompt: str = "",
    max_tokens: int = 512,
    max_input_chars: int = _DEFAULT_MAX_INPUT_CHARS,
    timeout_s: float = 15.0,
    max_retries: int = 2,
    env: dict[str, str] | None = None,
    project_root: Path | None = None,
    custom_providers: list[dict[str, Any]] | None = None,
    base_url_overrides: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Send a single normalized request to a provider adapter with security & retry guards."""
    import os

    t0 = time.monotonic()
    e = dict(os.environ if env is None else env)
    spec = _lookup_provider_spec(provider_id, project_root=project_root, custom_providers=custom_providers)
    if spec is None:
        return {"ok": False, "provider": provider_id, "error_code": "unknown_provider", "error": f"Unknown provider '{provider_id}'", "secrets_exposed": False}

    pid = str(spec["id"])
    proto = str(spec.get("protocol") or "openai_chat")
    if tier not in VALID_TIERS:
        return {"ok": False, "provider": pid, "error_code": "invalid_tier", "error": f"Unknown tier '{tier}'", "secrets_exposed": False}
    if len(str(prompt or "")) + len(str(system_prompt or "")) > max(1, int(max_input_chars)):
        return {"ok": False, "provider": pid, "error_code": "budget_exceeded", "error": f"Input exceeds max_input_chars={max_input_chars}", "secrets_exposed": False}

    clamped_tokens = max(1, min(16384, int(max_tokens)))
    models = spec.get("models") or {}
    model_id = str(model or models.get(tier) or models.get("T1") or "")
    if not model_id:
        return {"ok": False, "provider": pid, "error_code": "missing_model", "error": f"No model configured for {pid}/{tier}", "secrets_exposed": False}

    overrides = base_url_overrides or {}
    base_url = str(overrides.get(pid) or "")
    if not base_url:
        if pid == "ollama" and e.get("OLLAMA_HOST"):
            base_url = str(e["OLLAMA_HOST"]).strip()
        elif pid == "lm_studio" and e.get("LM_STUDIO_BASE_URL"):
            base_url = str(e["LM_STUDIO_BASE_URL"]).strip()
        elif pid == "azure_ai" and e.get("AZURE_OPENAI_ENDPOINT"):
            base_url = str(e["AZURE_OPENAI_ENDPOINT"]).strip()
        elif pid == "openai_compatible" and e.get("OPENAI_BASE_URL"):
            base_url = str(e["OPENAI_BASE_URL"]).strip()
        else:
            base_url = str(spec.get("default_base_url") or "")

    api_key, secret_vals = _resolve_api_key(spec, e)
    if proto == "aws_converse":
        for aws_k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
            av = str(e.get(aws_k) or "").strip()
            if len(av) >= 6 and av not in secret_vals:
                secret_vals.append(av)
    is_local_keyless = spec.get("kind") == "local" or pid == "openai_compatible"
    if not api_key and not is_local_keyless and proto != "aws_converse":
        return {"ok": False, "provider": pid, "model": model_id, "protocol": proto, "error_code": "missing_credentials", "error": f"Missing API key env var for '{pid}'", "secrets_exposed": False}

    req, build_code, build_err = _build_request(spec, base_url, model_id, prompt, system_prompt, api_key, clamped_tokens, env=e)
    if req is None:
        return {"ok": False, "provider": pid, "model": model_id, "protocol": proto, "error_code": build_code, "error": sanitize_error_text(build_err, secret_vals), "secrets_exposed": False}

    retries = max(0, min(4, int(max_retries)))
    last_code = "network_error"
    last_err = "unknown error"
    attempt_count = 0

    for attempt in range(retries + 1):
        attempt_count = attempt + 1
        try:
            with urllib.request.urlopen(req, timeout=float(timeout_s)) as resp:
                raw_body = resp.read().decode("utf-8", errors="replace")
            payload = json.loads(raw_body)
            if not isinstance(payload, dict):
                return {"ok": False, "provider": pid, "model": model_id, "protocol": proto, "error_code": "invalid_response", "error": "Response JSON is not an object", "attempts_made": attempt_count, "secrets_exposed": False}
            text, usage = _parse_response(proto, payload)
            return {
                "ok": True,
                "provider": pid,
                "model": model_id,
                "protocol": proto,
                "text": text,
                "usage": usage,
                "latency_ms": round((time.monotonic() - t0) * 1000.0, 1),
                "attempts_made": attempt_count,
                "secrets_exposed": False,
            }
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="replace")
            except Exception:
                err_body = ""
            last_err = sanitize_error_text(f"HTTP {exc.code}: {err_body or exc.reason}", secret_vals)
            if exc.code in (401, 403):
                last_code = "auth_error"
                break
            if exc.code == 429:
                last_code = "rate_limit"
            elif 500 <= exc.code < 600:
                last_code = "server_error"
            else:
                last_code = "client_error"
                break
        except TimeoutError as exc:
            last_code = "timeout"
            last_err = sanitize_error_text(str(exc) or "request timed out", secret_vals)
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", exc)
            if isinstance(reason, TimeoutError) or "timed out" in str(reason).lower():
                last_code = "timeout"
            else:
                last_code = "network_error"
            last_err = sanitize_error_text(str(reason), secret_vals)
        except json.JSONDecodeError as exc:
            last_code = "invalid_response"
            last_err = sanitize_error_text(f"Invalid JSON response: {exc}", secret_vals)
            break

        if attempt < retries:
            time.sleep(min(0.4, 0.05 * (2 ** attempt)))

    return {
        "ok": False,
        "provider": pid,
        "model": model_id,
        "protocol": proto,
        "error_code": last_code,
        "error": last_err,
        "latency_ms": round((time.monotonic() - t0) * 1000.0, 1),
        "attempts_made": attempt_count,
        "secrets_exposed": False,
    }


def invoke_with_fallback(
    providers: list[str],
    prompt: str,
    *,
    tier: str = "T1",
    system_prompt: str = "",
    max_tokens: int = 512,
    max_input_chars: int = _DEFAULT_MAX_INPUT_CHARS,
    timeout_s: float = 15.0,
    max_retries: int = 1,
    env: dict[str, str] | None = None,
    project_root: Path | None = None,
    custom_providers: list[dict[str, Any]] | None = None,
    base_url_overrides: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Try providers in order, falling back automatically on recoverable failures."""
    chain = [str(p).strip().lower() for p in providers if str(p).strip()]
    attempts: list[dict[str, Any]] = []
    for idx, pid in enumerate(chain):
        res = invoke_provider(
            pid,
            prompt,
            tier=tier,
            system_prompt=system_prompt,
            max_tokens=max_tokens,
            max_input_chars=max_input_chars,
            timeout_s=timeout_s,
            max_retries=max_retries,
            env=env,
            project_root=project_root,
            custom_providers=custom_providers,
            base_url_overrides=base_url_overrides,
        )
        attempts.append({
            "provider": pid,
            "ok": bool(res.get("ok")),
            "error_code": str(res.get("error_code") or ""),
            "error": str(res.get("error") or ""),
            "attempts_made": int(res.get("attempts_made") or 1),
        })
        if res.get("ok"):
            return {**res, "fallback_used": idx > 0, "attempts": attempts}
        if str(res.get("error_code") or "") not in _RECOVERABLE_ERROR_CODES:
            return {**res, "fallback_used": idx > 0, "attempts": attempts}
    return {
        "ok": False,
        "provider": chain[-1] if chain else "",
        "error_code": attempts[-1]["error_code"] if attempts else "no_providers",
        "error": attempts[-1]["error"] if attempts else "No providers specified",
        "fallback_used": len(attempts) > 1,
        "attempts": attempts,
        "secrets_exposed": False,
    }


def probe_local_providers(
    timeout_s: float = 1.5,
    *,
    env: dict[str, str] | None = None,
    base_url_overrides: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Read-only loopback probes for Ollama (`/api/tags`) and LM Studio (`/v1/models`)."""
    import os

    e = dict(os.environ if env is None else env)
    ov = base_url_overrides or {}
    targets = (
        ("ollama", str(ov.get("ollama") or e.get("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/") + "/api/tags", "models"),
        ("lm_studio", str(ov.get("lm_studio") or e.get("LM_STUDIO_BASE_URL") or "http://127.0.0.1:1234/v1").rstrip("/") + "/models", "data"),
    )
    results: dict[str, Any] = {}
    for pid, url, list_key in targets:
        ok_url, err_url = _validate_endpoint_url(url)
        if not ok_url:
            results[pid] = {"ok": False, "reachable": False, "models_count": 0, "error": err_url}
            continue
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
            with urllib.request.urlopen(req, timeout=float(timeout_s)) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            items = data.get(list_key) if isinstance(data, dict) else []
            cnt = len(items) if isinstance(items, list) else 0
            results[pid] = {"ok": True, "reachable": True, "models_count": cnt, "error": ""}
        except Exception as exc:
            results[pid] = {"ok": False, "reachable": False, "models_count": 0, "error": sanitize_error_text(str(exc))}
    return {"ok": True, "probes": results, "secrets_exposed": False}


__all__ = [
    "sanitize_error_text",
    "invoke_provider",
    "invoke_with_fallback",
    "probe_local_providers",
]
