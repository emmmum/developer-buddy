"""Model integration: how Detective Pip talks to Claude through the Anthropic API.

Everything that is specific to the model provider lives in this file. The
controller in agent.py only sees a "session" with three methods (add_user_text,
add_tool_results, next_turn), which is also what the scripted stand-in used by
the checks in checks/ implements.

The API key is passed in by the caller. It is never written to a file, a log,
a trace or an error message.
"""

from __future__ import annotations

import copy
import re
from pathlib import Path

import anthropic

import tools
from agent import REPORT_SCHEMA, ModelServiceError, ModelTurn, ToolCall

DEFAULT_MODEL = "claude-opus-5-5"
DEFAULT_EFFORT = "low"  # how much thinking the model spends per reply; this task is small
# Claude Haiku 4.5 has no effort setting and rejects the parameter, so it is left out for that model.
MODELS_WITHOUT_EFFORT = ("claude-haiku-4-5",)
MAX_OUTPUT_TOKENS = 8000  # room for the model's thinking plus a short report


def effort_for(model):
    """The effort level to request, or None for a model that has no such setting."""
    return None if model.startswith(MODELS_WITHOUT_EFFORT) else DEFAULT_EFFORT


SYSTEM_PROMPT = Path(__file__).with_name("system_prompt.txt").read_text(encoding="utf-8")

# The supplied tool descriptions say what each tool does. These sentences add
# when to use it and what comes back, which is what the model needs to choose well.
_WHEN_TO_USE = {
    "inspect_case": (
        "Returns the written requirements as a numbered list, plus the source code and the test code "
        "with line numbers. It does not run anything, so it cannot tell you whether the tests pass."
    ),
    "run_checks": (
        "Returns the tool's status, the exit code, the exact command and the complete output. This is "
        "the only source of test results: a test passed or failed only if this output says so. If the "
        "status is timeout, or the output shows that pytest could not start, the tests did not run."
    ),
}
_REASON = {
    "type": "string",
    "description": (
        "One short sentence a beginner could check: why this is the right action now. "
        "If an earlier tool result led you here, name what you saw in it."
    ),
}


def build_tool_definitions():
    """Turn the supplied tools.TOOL_DESCRIPTIONS into the API's tool format."""
    definitions = []
    for supplied in tools.TOOL_DESCRIPTIONS:
        schema = copy.deepcopy(supplied["parameters"])
        schema["properties"]["reason"] = _REASON
        schema["required"] = ["case_id", "reason"]
        schema["additionalProperties"] = False
        definitions.append(
            {
                "name": supplied["name"],
                "description": f'{supplied["description"]} {_WHEN_TO_USE[supplied["name"]]}',
                "input_schema": schema,
                "strict": True,
            }
        )
    return definitions


class ClaudeSession:
    """One conversation with Claude: one investigation, start to finish.

    The history only ever grows. Each reply is stored exactly as it arrived,
    because the API requires the model's earlier turns to come back unchanged.
    """

    def __init__(self, api_key, model=DEFAULT_MODEL, effort="auto"):
        self.model = model
        self._api_key = (api_key or "").strip()
        self._client = None
        self._messages = []
        self._tools = build_tool_definitions()
        self._output_config = {"format": {"type": "json_schema", "schema": REPORT_SCHEMA}}
        if effort == "auto":
            effort = effort_for(model)
        if effort:
            self._output_config["effort"] = effort

    def add_user_text(self, text):
        self._messages.append({"role": "user", "content": text})

    def add_tool_results(self, results):
        self._messages.append(
            {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": result["tool_use_id"],
                        "content": result["content"],
                        "is_error": bool(result.get("is_error")),
                    }
                    for result in results
                ],
            }
        )

    def next_turn(self, timeout):
        """Send the conversation so far and return the model's next reply."""
        if not self._api_key:
            raise ModelServiceError(**MISSING_KEY, sent=False)
        if self._client is None:
            # max_retries=0: the controller counts every request, so nothing may retry out of its sight.
            self._client = anthropic.Anthropic(api_key=self._api_key, max_retries=0)
        try:
            response = self._client.messages.create(
                model=self.model,
                max_tokens=MAX_OUTPUT_TOKENS,
                # The instructions and tools are the same in every run, so they are cached.
                system=[{"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}}],
                tools=self._tools,
                # One action per reply: the model must read a result before choosing the next action.
                tool_choice={"type": "auto", "disable_parallel_tool_use": True},
                output_config=self._output_config,
                cache_control={"type": "ephemeral"},  # also cache the growing conversation within a run
                messages=self._messages,
                timeout=timeout,
            )
        except anthropic.APIError as error:
            raise explain_api_error(error, self._api_key, self.model, timeout) from None
        self._messages.append({"role": "assistant", "content": response.content})
        text = "".join(block.text for block in response.content if block.type == "text")
        calls = [ToolCall(block.id, block.name, block.input) for block in response.content if block.type == "tool_use"]
        return ModelTurn(response.stop_reason or "", text, calls, _usage(response.usage))


def _usage(usage):
    names = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    return {name: getattr(usage, name, 0) or 0 for name in names}


# --- Turning service errors into messages a visitor can act on ------------------

REPLAY_HINT = "Meanwhile, 'Replay a saved run' at the top of the page shows a recorded run (clearly labeled as a replay)."

MISSING_KEY = {
    "kind": "missing_key",
    "title": "Pip's AI model is not connected",
    "detail": "This app has no API key for its AI model, so no request was sent and nothing was investigated.",
    "advice": "Visitors never need a key. If you own this app, add ANTHROPIC_API_KEY to the app's Secrets. "
    + REPLAY_HINT,
}

_MESSAGES = {
    "timeout": (
        "The AI service took too long to answer",
        "The app waited {timeout:.0f} seconds for the model and then stopped waiting, so that the page can never hang.",
        "Run again in a moment. " + REPLAY_HINT,
    ),
    "network": (
        "The app could not reach the AI service",
        "The connection to the model service failed before a reply arrived.",
        "Run again in a moment. " + REPLAY_HINT,
    ),
    "quota": (
        "This app's AI quota or credit has run out",
        "The model service refused the request because the app's usage limit, credit or account status "
        "does not allow more requests right now.",
        "Nothing you did caused this. The app owner needs to check the account with the model provider. "
        + REPLAY_HINT,
    ),
    "auth": (
        "The AI service did not accept this app's key",
        "The model service rejected the app's credentials, so Pip could not look at this case.",
        "Visitors never need a key. The app owner needs to check ANTHROPIC_API_KEY in the app's Secrets. "
        + REPLAY_HINT,
    ),
    "rate_limit": (
        "The AI service is receiving too many requests from this app",
        "The model service asked the app to slow down (a rate limit).",
        "Wait a minute, then run again. " + REPLAY_HINT,
    ),
    "model_not_found": (
        "The configured AI model is not available",
        "The model service does not offer the model this app is set up to use ({model}).",
        "The app owner needs to correct the model name in the app's settings. " + REPLAY_HINT,
    ),
    "overloaded": (
        "The AI service is temporarily unavailable",
        "The model service reported a temporary problem on its side.",
        "Wait a moment, then run again. " + REPLAY_HINT,
    ),
    "bad_request": (
        "The AI service rejected the app's request",
        "The model service did not accept the request this app sent. That is a problem on the app's side "
        "(its request or its account), not a problem with the classroom program.",
        "Please tell the app owner. " + REPLAY_HINT,
    ),
    "unknown": (
        "The AI service returned an unexpected error",
        "The model service answered with an error the app does not recognize.",
        "Run again in a moment. " + REPLAY_HINT,
    ),
}


def classify_api_error(error):
    """Sort an Anthropic SDK error into one of the kinds in _MESSAGES."""
    status = getattr(error, "status_code", None)
    name = type(error).__name__
    clues = " ".join(
        str(getattr(error, attribute, None) or "") for attribute in ("type", "error_code", "api_message")
    ).lower()
    if isinstance(error, anthropic.APITimeoutError) or status in (408, 504):
        return "timeout"
    if isinstance(error, anthropic.APIConnectionError):
        return "network"
    out_of_credit = any(clue in clues for clue in ("billing", "spend_limit", "on_hold", "credit balance"))
    if status == 402 or "SpendLimit" in name or "OnHold" in name or out_of_credit:
        return "quota"
    if status in (401, 403):
        return "auth"
    if status == 429:
        return "rate_limit"
    if status == 404:
        return "model_not_found"
    if status is not None and status >= 500:
        return "overloaded"
    if status in (400, 413, 422):
        return "bad_request"
    return "unknown"


def redact(text, api_key=""):
    """Remove anything that looks like a key before text is shown or stored."""
    if api_key:
        text = text.replace(api_key, "[key hidden]")
    return re.sub(r"sk-ant-[A-Za-z0-9_\-]+", "[key hidden]", text)


def explain_api_error(error, api_key="", model=DEFAULT_MODEL, timeout=0):
    """Build the ModelServiceError that the controller records and the page shows."""
    kind = classify_api_error(error)
    title, detail, advice = _MESSAGES[kind]
    status = getattr(error, "status_code", None)
    parts = [f"HTTP {status}" if status else type(error).__name__]
    if getattr(error, "type", None):
        parts.append(str(error.type))
    message = getattr(error, "api_message", None) or getattr(error, "message", None) or str(error)
    message = " ".join(redact(str(message), api_key).split())
    if message:
        parts.append(message if len(message) <= 200 else message[:200] + "...")
    return ModelServiceError(
        kind,
        title,
        detail.format(model=model, timeout=timeout),
        advice,
        technical=" · ".join(parts),
    )
