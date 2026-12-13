"""BriefReady backend: the web API.

Run from this folder:  uvicorn main:app --reload

Endpoints:
  GET  /api/health   {"status": "ok"}  (the page calls it as a wake-up call)
  POST /api/analyze  {"text": "..."}   (the whole pipeline, see pipeline.py)
  POST /api/reply    {"project_type", "texts", "points"}
                     (a client's reply, see pipeline.reply)

Privacy: nothing here logs or stores the pasted text, not even in errors.
"""

import logging
import os
import re
import time

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

import pipeline
import providers
from rate_limit import RateLimiter

load_dotenv()

# ---------------------------------------------------------------------------
# SETTINGS I MAY WANT TO TWEAK
# ---------------------------------------------------------------------------
MAX_CHARS = 6000              # longest pasted text
RATE_LIMIT_PER_IP = 10        # requests per window, for each IP
GLOBAL_RATE_LIMIT = 60        # requests per window, all IPs together
RATE_WINDOW_SECONDS = 60      # the window (a sliding minute)
RETRY_SKIP_AFTER_SECONDS = 30 # if the first AI call took longer, skip the retry

# Briefback: a client's reply (POST /api/reply)
MAX_REPLIES = 5               # replies for one request, counting the new one
MAX_TOTAL_CHARS = 20000       # the request and all replies together
MAX_CARRIED_POINTS = 200      # earlier points the page may send back

# Origins allowed to call this API from a browser. Set ALLOWED_ORIGINS in
# the environment (comma separated) to change them.
DEFAULT_ALLOWED_ORIGINS = "http://localhost:5173"

# What the page shows when something goes wrong. Friendly, and never any
# detail from the request.
MESSAGES = {
    "empty_text": "Please paste a client request first.",
    "text_too_long": f"That is too long. Please keep it under {MAX_CHARS:,} characters.",
    "invalid_request": "I could not read that request. Please send the text and try again.",
    "rate_limited": "Too many requests. Please wait a minute and try again.",
    "ai_busy": "The AI service is busy right now. Please try again in a minute.",
    "no_ai_key": (
        "No AI key is set on the server. Add GEMINI_API_KEY or GROQ_API_KEY "
        "to backend/.env and restart."),
    "reply_empty": "Please paste the client's reply first.",
    "too_many_replies": (
        f"That is more than {MAX_REPLIES} replies. Please start over with a new request."),
    "total_too_long": (
        f"The request and replies together are over {MAX_TOTAL_CHARS:,} characters. "
        "Please start over with a shorter request."),
    "server_error": "Something went wrong on my side. Please try again in a minute.",
}
# ---------------------------------------------------------------------------

# The most bytes a body may be before I even read it. A character takes
# at most 4 bytes in UTF-8. The extra is room for the JSON around it.
MAX_BODY_BYTES = MAX_CHARS * 4 + 1000
# The same for a reply. It carries the earlier texts and the earlier points.
MAX_REPLY_BODY_BYTES = MAX_TOTAL_CHARS * 4 + MAX_CARRIED_POINTS * 2000 + 1000

_LONE_SURROGATE = re.compile("[\ud800-\udfff]")

logger = logging.getLogger("briefready")


def read_allowed_origins(value=None):
    """The allowed origins, from ALLOWED_ORIGINS (comma separated)."""
    if value is None:
        value = os.environ.get("ALLOWED_ORIGINS", "")
    # A browser sends the origin without a trailing slash, so strip it here.
    origins = [o.strip().rstrip("/") for o in value.split(",") if o.strip()]
    origins = [o for o in origins if o]
    return origins or [DEFAULT_ALLOWED_ORIGINS]


def client_ip(request):
    """The caller's IP. First value of X-Forwarded-For if there is one."""
    forwarded = request.headers.get("x-forwarded-for", "")
    first = forwarded.split(",")[0].strip()
    if first:
        return first
    return request.client.host if request.client else "unknown"


def error_response(status_code, code, headers=None):
    return JSONResponse(
        status_code=status_code,
        content={"error": code, "message": MESSAGES[code]},
        headers=headers,
    )


def startup_line(env=None):
    """One line for the log at startup: which keys are set. Never a key."""
    gemini, groq = providers.key_status(env)
    word = {True: "set", False: "not set"}
    line = f"AI keys: GEMINI_API_KEY {word[gemini]}, GROQ_API_KEY {word[groq]}."
    if not (gemini or groq):
        line += " Analysis will fail until one is set in backend/.env."
    return line


def clean_text(text):
    """Replace a lone surrogate (half of an emoji, from a broken paste) with U+FFFD.

    A browser can send one, and it cannot be encoded as UTF-8, so the AI call
    would fail with a server error that no retry can fix.
    """
    return _LONE_SURROGATE.sub("\ufffd", text)


def reply_problem(body):
    """The error code for a reply body that is not acceptable, or None.

    The body is {"project_type", "texts": [request, ...replies, new reply],
    "points": [...]}. The checks are cheap and need no AI.
    """
    if not isinstance(body, dict):
        return "invalid_request"
    texts, points = body.get("texts"), body.get("points")
    if not isinstance(body.get("project_type"), str):
        return "invalid_request"
    if not isinstance(texts, list) or len(texts) < 2:
        return "invalid_request"
    if not all(isinstance(t, str) for t in texts):
        return "invalid_request"
    if not isinstance(points, list) or len(points) > MAX_CARRIED_POINTS:
        return "invalid_request"
    if not texts[0].strip():
        return "invalid_request"
    if not texts[-1].strip():
        return "reply_empty"
    if len(texts) - 1 > MAX_REPLIES:
        return "too_many_replies"
    if any(len(t) > MAX_CHARS for t in texts):
        return "text_too_long"
    if sum(len(t) for t in texts) > MAX_TOTAL_CHARS:
        return "total_too_long"
    return None


def create_app(allowed_origins=None, limiter=None, ai_client=None, env=None,
               clock=time.monotonic):
    """Build the app. The arguments are for tests (a fake AI, a fake clock)."""
    app = FastAPI(title="BriefReady")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins if allowed_origins is not None else read_allowed_origins(),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        allow_credentials=False,
    )

    if limiter is None:
        limiter = RateLimiter(RATE_LIMIT_PER_IP, GLOBAL_RATE_LIMIT, RATE_WINDOW_SECONDS)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.post("/api/analyze")
    async def analyze(request: Request):
        # Every analyze request counts, even a bad one.
        if not limiter.allow(client_ip(request)):
            return error_response(
                429, "rate_limited", headers={"Retry-After": str(RATE_WINDOW_SECONDS)})

        # I read the body myself. FastAPI's own 422 error would repeat the
        # submitted text back to the caller.
        length = request.headers.get("content-length", "")
        if length.isdigit() and int(length) > MAX_BODY_BYTES:
            return error_response(400, "text_too_long")
        try:
            body = await request.json()
        except ValueError:
            return error_response(400, "invalid_request")
        if not isinstance(body, dict) or not isinstance(body.get("text"), str):
            return error_response(400, "invalid_request")

        text = clean_text(body["text"])
        if not text.strip():
            return error_response(400, "empty_text")
        if len(text) > MAX_CHARS:
            return error_response(400, "text_too_long")

        if not providers.has_any_key(env):
            return error_response(503, "no_ai_key")

        try:
            result = await run_in_threadpool(
                pipeline.analyze, text, client=ai_client, env=env,
                clock=clock, retry_skip_after=RETRY_SKIP_AFTER_SECONDS,
            )
        except providers.AllProvidersFailed:
            return error_response(503, "ai_busy")
        except Exception as error:
            # Only the kind of error is logged. Never its message, which
            # could hold part of the text.
            logger.error("analyze failed: %s", type(error).__name__)
            return error_response(500, "server_error")
        return result

    @app.post("/api/reply")
    async def reply(request: Request):
        # The same limiter as /api/analyze, so a reply counts like a request.
        if not limiter.allow(client_ip(request)):
            return error_response(
                429, "rate_limited", headers={"Retry-After": str(RATE_WINDOW_SECONDS)})

        length = request.headers.get("content-length", "")
        if length.isdigit() and int(length) > MAX_REPLY_BODY_BYTES:
            return error_response(400, "total_too_long")
        try:
            body = await request.json()
        except ValueError:
            return error_response(400, "invalid_request")
        problem = reply_problem(body)
        if problem:
            return error_response(400, problem)
        texts = [clean_text(t) for t in body["texts"]]

        if not providers.has_any_key(env):
            return error_response(503, "no_ai_key")

        try:
            result = await run_in_threadpool(
                pipeline.reply, body["project_type"], texts, body["points"],
                client=ai_client, env=env,
                clock=clock, retry_skip_after=RETRY_SKIP_AFTER_SECONDS,
            )
        except providers.AllProvidersFailed:
            return error_response(503, "ai_busy")
        except Exception as error:
            logger.error("reply failed: %s", type(error).__name__)
            return error_response(500, "server_error")
        return result

    return app


print(startup_line(), flush=True)
app = create_app()
