"""AI providers: call Gemini and Groq over plain REST with httpx.

No SDKs. One function does the work: call_json(). It tries the providers
in a fixed order and moves to the next one when a provider fails.

Order: main Gemini model, second Gemini model, then Groq.

Safety rules in this file:
  - API keys are read from environment variables when a call is made.
  - A key is only ever sent in a request header. It is never in a URL.
  - Errors keep a short reason code only. No key, no response body,
    no pasted text. Nothing is logged here.
"""

import json
import os

import httpx

# ---------------------------------------------------------------------------
# SETTINGS I MAY WANT TO TWEAK
# ---------------------------------------------------------------------------
# Seconds to wait for one provider before moving to the next one.
TIMEOUT_SECONDS = 15

# Model names. Each can be changed with an environment variable.
DEFAULT_GEMINI_MODEL_MAIN = "gemini-3.5-flash-lite"
DEFAULT_GEMINI_MODEL_FALLBACK = "gemini-3.1-flash-lite"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"

# Environment variable names.
ENV_GEMINI_KEY = "GEMINI_API_KEY"
ENV_GROQ_KEY = "GROQ_API_KEY"
ENV_GEMINI_MODEL_MAIN = "GEMINI_MODEL_MAIN"
ENV_GEMINI_MODEL_FALLBACK = "GEMINI_MODEL_FALLBACK"
ENV_GROQ_MODEL = "GROQ_MODEL"

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

# How repeatable the answers are. None means "do not send this setting".
# Gemini: Google strongly advises keeping the default temperature for Gemini 3.x
# models (lower values can degrade answers), so none is sent. A fixed seed is
# sent, which Google supports as a best effort.
# Groq: 0 is the lowest temperature. A fixed seed is sent, best effort.
# Neither provider guarantees the same answer every time.
GEMINI_TEMPERATURE = None
GEMINI_SEED = 7
GROQ_TEMPERATURE = 0
GROQ_SEED = 7
# ---------------------------------------------------------------------------


class AllProvidersFailed(Exception):
    """Every provider failed, or none had a key.

    The page turns this into a friendly "busy, try again in a minute"
    message. `failures` is a list of (provider, reason) pairs. The reason
    is a short code like "rate_limit". It never holds a key or any text.
    """

    def __init__(self, failures):
        self.failures = list(failures)
        summary = ", ".join(f"{p}: {r}" for p, r in self.failures)
        super().__init__(f"All AI providers failed or are busy. ({summary})")


class _ProviderFailed(Exception):
    """One provider failed. The message is only a reason code."""


def _provider_list(env):
    """The providers in order, as (kind, model, key). The key may be empty."""
    gemini_key = (env.get(ENV_GEMINI_KEY) or "").strip()
    groq_key = (env.get(ENV_GROQ_KEY) or "").strip()
    return [
        ("gemini", env.get(ENV_GEMINI_MODEL_MAIN) or DEFAULT_GEMINI_MODEL_MAIN, gemini_key),
        ("gemini", env.get(ENV_GEMINI_MODEL_FALLBACK) or DEFAULT_GEMINI_MODEL_FALLBACK, gemini_key),
        ("groq", env.get(ENV_GROQ_MODEL) or DEFAULT_GROQ_MODEL, groq_key),
    ]


def key_status(env=None):
    """Which keys are set: (gemini_set, groq_set). Only True or False, never a key."""
    env = os.environ if env is None else env
    gemini = bool((env.get(ENV_GEMINI_KEY) or "").strip())
    groq = bool((env.get(ENV_GROQ_KEY) or "").strip())
    return gemini, groq


def has_any_key(env=None):
    """True if at least one provider has a key."""
    return any(key_status(env))


def _gemini_schema(schema):
    """Turn my JSON schema into the form Gemini's responseSchema uses.

    Gemini writes types in capitals (OBJECT, STRING) and does not take
    additionalProperties.
    """
    if isinstance(schema, dict):
        out = {}
        for k, v in schema.items():
            if k == "additionalProperties":
                continue
            out[k] = v.upper() if k == "type" and isinstance(v, str) else _gemini_schema(v)
        return out
    if isinstance(schema, list):
        return [_gemini_schema(v) for v in schema]
    return schema


def _set_if_given(target, name, value):
    """Add a setting to a request body, unless it is None."""
    if value is not None:
        target[name] = value


def _build_request(kind, model, key, system_prompt, user_prompt, schema):
    """Return (url, headers, body) for one provider."""
    if kind == "gemini":
        url = GEMINI_URL.format(model=model)
        headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
        body = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": _gemini_schema(schema),
            },
        }
        _set_if_given(body["generationConfig"], "temperature", GEMINI_TEMPERATURE)
        _set_if_given(body["generationConfig"], "seed", GEMINI_SEED)
    else:
        url = GROQ_URL
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        body = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "brief_points", "strict": True, "schema": schema},
            },
        }
        _set_if_given(body, "temperature", GROQ_TEMPERATURE)
        _set_if_given(body, "seed", GROQ_SEED)
    return url, headers, body


def _answer_text(kind, payload):
    """Pull the model's text out of a provider's reply. Raise if not there."""
    try:
        if kind == "gemini":
            parts = payload["candidates"][0]["content"]["parts"]
            text = "".join(
                p.get("text", "") for p in parts if not p.get("thought")
            )
        else:
            text = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, AttributeError):
        raise _ProviderFailed("bad_response") from None
    if not isinstance(text, str) or not text.strip():
        raise _ProviderFailed("bad_response")
    return text


def _call_one(client, kind, model, key, system_prompt, user_prompt, schema, validate):
    """Call one provider. Return the validated data or raise _ProviderFailed."""
    url, headers, body = _build_request(kind, model, key, system_prompt, user_prompt, schema)
    try:
        response = client.post(url, headers=headers, json=body)
    except httpx.TimeoutException:
        raise _ProviderFailed("timeout") from None
    except httpx.HTTPError:
        raise _ProviderFailed("network_error") from None

    status = response.status_code
    if status == 429:
        raise _ProviderFailed("rate_limit")
    if status >= 500:
        raise _ProviderFailed("server_error")
    if status >= 400:
        raise _ProviderFailed("rejected")

    try:
        payload = response.json()
    except ValueError:
        raise _ProviderFailed("invalid_json") from None
    text = _answer_text(kind, payload)
    try:
        data = json.loads(text)
    except ValueError:
        raise _ProviderFailed("invalid_json") from None
    try:
        return validate(data)
    except ValueError:
        raise _ProviderFailed("bad_shape") from None


def call_json(system_prompt, user_prompt, schema, validate, client=None, env=None):
    """Ask the providers in order until one gives valid JSON.

    validate(data) must return the checked data, or raise ValueError.
    Returns (data, provider_used), for example
    ("...", "gemini/gemini-3.5-flash-lite").
    Raises AllProvidersFailed if none works.

    client: an httpx.Client. Tests pass one with a fake transport.
    env: a dict of environment variables. Default is the real environment.
    """
    env = os.environ if env is None else env
    own_client = client is None
    if own_client:
        client = httpx.Client(timeout=TIMEOUT_SECONDS)

    failures = []
    try:
        for kind, model, key in _provider_list(env):
            name = f"{kind}/{model}"
            if not key:
                failures.append((name, "no_key"))
                continue
            try:
                data = _call_one(client, kind, model, key,
                                 system_prompt, user_prompt, schema, validate)
            except _ProviderFailed as reason:
                failures.append((name, str(reason)))
                continue
            return data, name
    finally:
        if own_client:
            client.close()
    raise AllProvidersFailed(failures)
