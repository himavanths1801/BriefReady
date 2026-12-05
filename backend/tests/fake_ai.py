"""A fake AI server for tests. No network.

FakeAI is a handler for httpx.MockTransport. It records every request and
answers each provider (by model name) as I tell it to.
"""

import json

import httpx

KEYS = {"GEMINI_API_KEY": "gem-SECRET-key-111", "GROQ_API_KEY": "groq-SECRET-key-222"}

MAIN = "gemini-3.5-flash-lite"
FALLBACK = "gemini-3.1-flash-lite"
GROQ = "openai/gpt-oss-120b"

GOOD = {"project_type": "website", "points": []}


def gemini_reply(data):
    text = data if isinstance(data, str) else json.dumps(data)
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})


def groq_reply(data):
    text = data if isinstance(data, str) else json.dumps(data)
    return httpx.Response(200, json={"choices": [{"message": {"content": text}}]})


class FakeAI:
    def __init__(self, behaviour=None):
        # behaviour: model name -> data (a dict), or a callable(request) -> Response
        self.behaviour = behaviour or {}
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        model, kind = self.identify(request)
        what = self.behaviour.get(model, GOOD)
        if callable(what):
            return what(request)
        return gemini_reply(what) if kind == "gemini" else groq_reply(what)

    @staticmethod
    def identify(request):
        if request.url.host == "api.groq.com":
            return json.loads(request.content)["model"], "groq"
        # .../models/<model>:generateContent
        model = request.url.path.split("/models/")[1].split(":")[0]
        return model, "gemini"

    def client(self):
        return httpx.Client(transport=httpx.MockTransport(self))

    def models_called(self):
        return [self.identify(r)[0] for r in self.requests]

    def body(self, index=0):
        return json.loads(self.requests[index].content)


def status(code):
    return lambda request: httpx.Response(code, json={"error": "x"})


def timeout(request):
    raise httpx.ReadTimeout("too slow", request=request)


def not_json(request):
    return gemini_reply("this is not json {")
