"""A scripted stand-in for the language model, used only by the checks in this folder.

It replays prepared replies in order and records everything the controller
sends to it, so the checks can exercise the bounded loop without the network
or an API key. It decides nothing, which is why the app never uses it: the app
always talks to the real model through model_client.ClaudeSession.
"""

import itertools
import json

from agent import ModelTurn, ToolCall

_call_ids = itertools.count(1)

CALCULATOR_REPORT = {
    "requirement_numbers": [3],
    "requirement_meaning": "Dividing 7 by 2 has to give 3.5.",
    "test_status": "some_failed",
    "evidence_lines": ["E   assert 3 == 3.5", "1 failed, 6 passed"],
    "evidence_meaning": "One test expected 3.5 but the program returned 3.",
    "finding": "divide uses // on line 18, which drops the fraction.",
    "answer": "One of the seven tests fails: divide(7, 2) returns 3 instead of 3.5.",
    "next_step": "Try changing // to / on line 18 and run the tests again.",
    "next_step_kind": "behavior_change",
    "developer_decision": "Whether whole-number results may become decimals such as 4.0.",
    "limitation": "Only the seven supplied tests were run.",
    "glossary": [{"term": "floor division", "meaning": "Division that throws away the fraction."}],
}

TASK_COUNTER_REPORT = {
    "requirement_numbers": [2],
    "requirement_meaning": "Count only the tasks that are marked as done.",
    "test_status": "all_passed",
    "evidence_lines": ["3 passed"],
    "evidence_meaning": "All three supplied tests ran and passed.",
    "finding": "The supplied checks passed and no defect was confirmed.",
    "answer": "All three supplied tests pass.",
    "next_step": "Add a test for a list in which every task is done.",
    "next_step_kind": "add_tests",
    "developer_decision": "What should happen when a task has no done field.",
    "limitation": "Passing tests only cover the inputs they try.",
    "glossary": [],
}


class ScriptedSession:
    """Has the same three methods as model_client.ClaudeSession."""

    model = "scripted-stand-in"

    def __init__(self, *turns):
        self.turns = list(turns)
        self.sent = []  # what the controller sent, in order: ("text", str) or ("tool_results", list)
        self.requests = 0  # how many replies the controller asked for
        self.timeouts = []

    def add_user_text(self, text):
        self.sent.append(("text", text))

    def add_tool_results(self, results):
        self.sent.append(("tool_results", results))

    def next_turn(self, timeout):
        self.requests += 1
        self.timeouts.append(timeout)
        if not self.turns:
            raise AssertionError("the controller asked for more replies than the script contains")
        turn = self.turns.pop(0)
        if callable(turn):
            turn = turn()
        if isinstance(turn, Exception):
            raise turn
        return turn

    def texts(self):
        """Every plain message the controller sent: the task first, then any corrections."""
        return [content for kind, content in self.sent if kind == "text"]

    def tool_messages(self):
        """The text of every tool result the controller sent back to the model."""
        return [result["content"] for kind, results in self.sent if kind == "tool_results" for result in results]


def ask_raw(tool, arguments):
    """A reply that requests one tool with exactly these arguments, valid or not."""
    return ModelTurn("tool_use", tool_calls=[ToolCall(f"call_{next(_call_ids)}", tool, arguments)])


def ask(tool, case_id="calculator", reason="I want to see this before I decide."):
    """A reply that requests one tool in the normal way."""
    return ask_raw(tool, {"case_id": case_id, "reason": reason})


def ask_many(*tool_names, case_id="calculator"):
    """One reply that requests several tools at once."""
    calls = [ask(name, case_id).tool_calls[0] for name in tool_names]
    return ModelTurn("tool_use", tool_calls=calls)


def report(base=CALCULATOR_REPORT, **changes):
    """A reply that is a final report: the calculator one unless told otherwise."""
    return ModelTurn("end_turn", text=json.dumps({**base, **changes}))
