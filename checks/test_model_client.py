"""Checks for model_client.py: what is sent to the model service and how its errors are explained.

No request leaves the machine. Errors are built with the SDK's own error
classes, and the checks that need a client get a fake one (fake_api.py) that
records what it was asked to send.
"""

import copy
import re

import anthropic
import pytest

import agent
import model_client
import tools
from fake_api import FAKE_KEY, REQUEST, status_error, tool_reply


# --- Tool definitions and the prompt ---------------------------------------------


def test_tool_definitions_are_built_from_the_supplied_descriptions():
    supplied_before = copy.deepcopy(tools.TOOL_DESCRIPTIONS)
    definitions = model_client.build_tool_definitions()

    assert tools.TOOL_DESCRIPTIONS == supplied_before  # the supplied descriptions themselves are not modified
    assert [definition["name"] for definition in definitions] == ["inspect_case", "run_checks"]
    for definition, supplied in zip(definitions, supplied_before):
        assert definition["description"].startswith(supplied["description"])
        assert definition["input_schema"]["properties"]["case_id"] == supplied["parameters"]["properties"]["case_id"]
        assert definition["input_schema"]["required"] == ["case_id", "reason"]


def test_system_prompt_names_both_tools_and_every_report_field():
    for tool in agent.TOOL_FUNCTIONS:
        assert f"- {tool}:" in model_client.SYSTEM_PROMPT
    for name in agent.REPORT_SCHEMA["required"]:
        assert f"- {name}:" in model_client.SYSTEM_PROMPT
    for value in agent.TEST_STATUSES + agent.NEXT_STEP_KINDS:
        assert f'"{value}"' in model_client.SYSTEM_PROMPT


def test_the_instructions_hold_no_answer_for_a_bundled_case():
    """What a program does, and what its tests show, has to reach the model through the tools."""
    told = model_client.SYSTEM_PROMPT + " ".join(tool["description"] for tool in model_client.build_tool_definitions())
    for case in tools.CASES.values():
        code = (tools.ROOT / case["source"]).read_text() + (tools.ROOT / case["tests"]).read_text()
        for name in re.findall(r"^\s*(?:def|class) (\w+)", code, flags=re.M):
            assert not re.search(rf"\b{name}\b", told), f"the instructions mention {name}"
    for clue in ("//", "3.5", "ZeroDivisionError", "floor division", "empty list"):
        assert clue not in told


# --- The request -----------------------------------------------------------------


def test_request_carries_the_prompt_the_tools_and_the_report_format(fake_service):
    fake_service.replies.append(tool_reply())
    session = model_client.ClaudeSession(FAKE_KEY)
    session.add_user_text("the task")
    turn = session.next_turn(timeout=30)

    assert fake_service.client_options == [{"api_key": FAKE_KEY, "max_retries": 0}]  # the controller counts every request
    request = fake_service.requests[0]
    assert request["model"] == model_client.DEFAULT_MODEL == "claude-opus-5-5"
    assert request["system"][0]["text"] == model_client.SYSTEM_PROMPT
    assert [tool["name"] for tool in request["tools"]] == ["inspect_case", "run_checks"]
    assert request["tool_choice"] == {"type": "auto", "disable_parallel_tool_use": True}  # the model chooses, one action at a time
    assert request["output_config"]["format"] == {"type": "json_schema", "schema": agent.REPORT_SCHEMA}
    assert request["output_config"]["effort"] == "low"
    assert request["timeout"] == 30
    assert request["messages"] == [{"role": "user", "content": "the task"}]

    assert turn.stop_reason == "tool_use"
    assert [(call.name, call.arguments["case_id"]) for call in turn.tool_calls] == [("inspect_case", "calculator")]
    assert turn.usage["input_tokens"] == 900


def test_tool_results_go_back_to_the_model_and_the_history_only_grows(fake_service):
    fake_service.replies.extend([tool_reply(), tool_reply("run_checks")])
    session = model_client.ClaudeSession(FAKE_KEY)
    session.add_user_text("the task")
    session.next_turn(timeout=30)
    session.add_tool_results([{"tool_use_id": "toolu_1", "content": "the real result", "is_error": False}])
    session.next_turn(timeout=30)

    first, second = (request["messages"] for request in fake_service.requests)
    assert second[: len(first)] == first
    assert [message["role"] for message in second] == ["user", "assistant", "user"]
    assert second[1]["content"][0].name == "inspect_case"  # the model's own turn, stored as it arrived
    assert second[2]["content"] == [
        {"type": "tool_result", "tool_use_id": "toolu_1", "content": "the real result", "is_error": False}
    ]
    assert len(fake_service.client_options) == 1  # one client for the whole run


def test_effort_is_left_out_for_a_model_that_has_no_such_setting(fake_service):
    fake_service.replies.append(tool_reply())
    session = model_client.ClaudeSession(FAKE_KEY, model="claude-haiku-4-5")
    session.add_user_text("the task")
    session.next_turn(timeout=30)

    assert "effort" not in fake_service.requests[0]["output_config"]
    assert fake_service.requests[0]["output_config"]["format"]["schema"] == agent.REPORT_SCHEMA


def test_without_a_key_no_client_is_created_and_nothing_is_sent(fake_service):
    for missing in ("", "   ", None):
        session = model_client.ClaudeSession(missing)
        session.add_user_text("the task")
        with pytest.raises(agent.ModelServiceError) as caught:
            session.next_turn(timeout=30)

        assert caught.value.kind == "missing_key"
        assert caught.value.sent is False
    assert fake_service.client_options == [] and fake_service.requests == []


def test_service_error_is_explained_and_the_conversation_is_left_as_it_was(fake_service):
    fake_service.replies.extend([status_error(529, "overloaded_error", "Overloaded", anthropic.OverloadedError), tool_reply()])
    session = model_client.ClaudeSession(FAKE_KEY)
    session.add_user_text("the task")
    with pytest.raises(agent.ModelServiceError) as caught:
        session.next_turn(timeout=30)
    session.next_turn(timeout=30)  # the controller's one retry sends the same conversation again

    assert caught.value.kind == "overloaded"
    assert caught.value.sent is True
    assert fake_service.requests[0]["messages"] == fake_service.requests[1]["messages"]


# --- Explaining errors -----------------------------------------------------------


@pytest.mark.parametrize(
    "error, kind",
    [
        (anthropic.APITimeoutError(REQUEST), "timeout"),
        (status_error(408, "timeout_error", cls=anthropic.RequestTimeoutError), "timeout"),
        (status_error(504, "timeout_error", cls=anthropic.GatewayTimeoutError), "timeout"),
        (anthropic.APIConnectionError(request=REQUEST), "network"),
        (status_error(401, "authentication_error", "invalid x-api-key", anthropic.AuthenticationError), "auth"),
        (status_error(403, "permission_error", cls=anthropic.PermissionDeniedError), "auth"),
        (status_error(429, "rate_limit_error", cls=anthropic.RateLimitError), "rate_limit"),
        (status_error(402, "billing_error", cls=anthropic.PaymentRequiredError), "quota"),
        (
            status_error(400, "invalid_request_error", "Your credit balance is too low to access the Anthropic API.", anthropic.BadRequestError),
            "quota",
        ),
        (
            status_error(429, "rate_limit_error", "Limit reached.", anthropic.RateLimitError, code="enforced_spend_limit_reached"),
            "quota",
        ),
        (status_error(429, "rate_limit_error", cls=anthropic.EnforcedSpendLimitReachedError), "quota"),
        (status_error(400, "invalid_request_error", cls=anthropic.OrganizationOnHoldError), "quota"),
        (status_error(400, "invalid_request_error", "max_tokens: field required", anthropic.BadRequestError), "bad_request"),
        (status_error(404, "not_found_error", "model: claude-nope", anthropic.NotFoundError), "model_not_found"),
        (status_error(500, "api_error", cls=anthropic.InternalServerError), "overloaded"),
        (status_error(503, "api_error", cls=anthropic.ServiceUnavailableError), "overloaded"),
        (status_error(529, "overloaded_error", "Overloaded", anthropic.OverloadedError), "overloaded"),
        (status_error(418, "api_error"), "unknown"),
    ],
)
def test_service_errors_are_sorted_into_kinds_a_visitor_can_act_on(error, kind):
    explained = model_client.explain_api_error(error, FAKE_KEY, "claude-opus-5-5", 45)

    assert model_client.classify_api_error(error) == kind
    assert explained.kind == kind
    assert explained.title and explained.detail and explained.advice
    assert "{" not in explained.detail  # every placeholder was filled in
    assert "Replay a saved run" in explained.advice  # a stopped run always points to the labeled replay


def test_only_temporary_problems_are_retried():
    assert set(agent.RETRYABLE_KINDS) == {"overloaded", "network"}


def test_error_details_never_contain_the_key():
    other_key = "sk-ant-api03-" + "Ab1_-" * 8
    error = status_error(401, "authentication_error", f"invalid x-api-key: {FAKE_KEY} (also seen: {other_key})")
    explained = model_client.explain_api_error(error, FAKE_KEY)

    everything = " ".join([explained.title, explained.detail, explained.advice, explained.technical, str(explained)])
    assert FAKE_KEY not in everything and other_key not in everything
    assert "sk-ant-" not in everything
    assert explained.technical.count("[key hidden]") == 2


def test_long_error_messages_are_shortened():
    explained = model_client.explain_api_error(status_error(400, "invalid_request_error", "word " * 200))

    assert len(explained.technical) < 300
