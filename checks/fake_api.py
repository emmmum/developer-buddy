"""A fake of the Anthropic SDK's client, used only by the checks in this folder.

model_client.ClaudeSession runs unchanged on top of it, so a check can see
exactly what the app would send and how it copes with each kind of failure,
while no request leaves the machine. Errors are built with the SDK's own
error classes.
"""

import copy
import json
from types import SimpleNamespace

import anthropic
import httpx2

REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
FAKE_KEY = "sk-ant-" + "x" * 24  # built here so that nothing key-shaped is stored in the repository


def status_error(status, error_type="api_error", message="Something went wrong.", cls=anthropic.APIStatusError, code=None):
    body = {"type": "error", "error": {"type": error_type, "message": message}}
    if code:
        body["error"]["details"] = {"error_code": code}
    return cls(message, response=httpx2.Response(status, request=REQUEST), body=body)


def _usage():
    return SimpleNamespace(input_tokens=900, output_tokens=40, cache_creation_input_tokens=0, cache_read_input_tokens=0)


def tool_reply(tool="inspect_case", call_id="toolu_1"):
    """What the SDK returns when the model asks for one tool."""
    block = SimpleNamespace(type="tool_use", id=call_id, name=tool, input={"case_id": "calculator", "reason": "Look first."})
    return SimpleNamespace(content=[block], stop_reason="tool_use", usage=_usage())


def report_reply(report):
    """What the SDK returns when the model writes its final report."""
    block = SimpleNamespace(type="text", text=json.dumps(report))
    return SimpleNamespace(content=[block], stop_reason="end_turn", usage=_usage())


class FakeService:
    """Stands where anthropic.Anthropic stands: records each request and plays back prepared replies."""

    def __init__(self):
        self.client_options = []
        self.requests = []
        self.replies = []

    def make_client(self, **options):
        self.client_options.append(options)
        return SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **request):
        self.requests.append(copy.deepcopy(request))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply
