"""Detective Pip's controller: one small, bounded agent loop.

The language model chooses every action and writes every explanation. This
module is the application side of the loop. It is the only code that executes
tools, it validates each requested action, it enforces the call limits, and it
checks the model's final report against the real tool results before anything
is shown as a finding.

run_investigation() returns plain JSON data, so the same record can be shown
live, kept in a session cache, or saved to a file and replayed later.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

import tools

MAX_MODEL_CALLS = 5
MAX_TOOL_RUNS = 4
MODEL_CALL_TIMEOUT_SECONDS = 45
RUN_DEADLINE_SECONDS = 120
MAX_REQUEST_CHARS = 500
DEFAULT_REQUEST = "Investigate this program and explain the most important result to a beginner."

TOOL_FUNCTIONS = {"inspect_case": tools.inspect_case, "run_checks": tools.run_checks}

TEST_STATUSES = ("all_passed", "some_failed", "did_not_run")
NEXT_STEP_KINDS = ("behavior_change", "refactoring", "add_tests", "fix_test_setup", "no_change_needed")
_TEXT_FIELDS = (
    "requirement_meaning",
    "evidence_meaning",
    "finding",
    "answer",
    "next_step",
    "developer_decision",
    "limitation",
)

# The shape of the final report. system_prompt.txt explains what each field means.
REPORT_SCHEMA = {
    "type": "object",
    "properties": {
        "requirement_numbers": {"type": "array", "items": {"type": "integer"}},
        "requirement_meaning": {"type": "string"},
        "test_status": {"type": "string", "enum": list(TEST_STATUSES)},
        "evidence_lines": {"type": "array", "items": {"type": "string"}},
        "evidence_meaning": {"type": "string"},
        "finding": {"type": "string"},
        "answer": {"type": "string"},
        "next_step": {"type": "string"},
        "next_step_kind": {"type": "string", "enum": list(NEXT_STEP_KINDS)},
        "developer_decision": {"type": "string"},
        "limitation": {"type": "string"},
        "glossary": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"term": {"type": "string"}, "meaning": {"type": "string"}},
                "required": ["term", "meaning"],
                "additionalProperties": False,
            },
        },
    },
    "required": [
        "requirement_numbers",
        "requirement_meaning",
        "test_status",
        "evidence_lines",
        "evidence_meaning",
        "finding",
        "answer",
        "next_step",
        "next_step_kind",
        "developer_decision",
        "limitation",
        "glossary",
    ],
    "additionalProperties": False,
}


@dataclass
class ToolCall:
    """One action the model asked for. The controller decides whether it runs."""

    id: str
    name: str
    arguments: object


@dataclass
class ModelTurn:
    """One reply from the model, reduced to what the controller needs."""

    stop_reason: str
    text: str = ""
    tool_calls: list = field(default_factory=list)
    usage: dict = field(default_factory=dict)


class ModelServiceError(Exception):
    """The model service gave no usable reply. It says nothing about the classroom code.

    `sent` is False when no request left the app at all (no key is configured).
    """

    def __init__(self, kind, title, detail, advice, sent=True, technical=""):
        super().__init__(title)
        self.kind, self.title, self.detail, self.advice = kind, title, detail, advice
        self.sent, self.technical = sent, technical


# A temporary service problem gets one more try. That second try is an ordinary
# model call and counts toward MAX_MODEL_CALLS like any other.
RETRYABLE_KINDS = ("overloaded", "network")
RETRY_PAUSE_SECONDS = 2


# --- Reading real tool results -------------------------------------------------

_SUMMARY_LINE = re.compile(r"\b\d+ (?:passed|failed|errors?)\b.*\bin \d+(?:\.\d+)?s\b")
_COUNT = re.compile(r"(\d+) (passed|failed|errors?)\b")


def read_check_result(result):
    """Read a raw run_checks result into the facts the app displays.

    The status comes from the exit code and pytest's own summary line. The
    model never supplies it, so the page cannot say "passed" for tests that
    failed or never ran. A missing pytest or a crash ends up as "did_not_run",
    which is a problem with the test setup and not a confirmed defect.
    """
    output = str(result.get("output", ""))
    exit_code = result.get("exit_code")
    summary = next(
        (line.strip(" =") for line in reversed(output.splitlines()) if _SUMMARY_LINE.search(line)), ""
    )
    counts = {"passed": 0, "failed": 0, "errors": 0}
    for number, word in _COUNT.findall(summary):
        counts["errors" if word.startswith("error") else word] += int(number)
    not_passed = counts["failed"] + counts["errors"]
    total = counts["passed"] + not_passed

    if result.get("status") == "timeout":
        status = "did_not_run"
        headline = "The test run timed out before it finished, so there is no test result."
    elif exit_code == 0 and counts["passed"] and not not_passed:
        status = "all_passed"
        headline = f"All {total} supplied tests passed."
    elif exit_code == 1 and not_passed:
        status = "some_failed"
        verb = "failed" if not counts["errors"] else "did not pass"
        headline = f"{not_passed} of {total} supplied tests {verb} ({counts['passed']} passed)."
    else:
        status = "did_not_run"
        headline = "The tests did not start or did not finish, so there is no test result."
    return {
        "status": status,
        "headline": headline,
        "tool_status": result.get("status"),
        "exit_code": exit_code,
        "command": result.get("command"),
        "summary_line": summary,
        "counts": counts,
        "failed_tests": re.findall(r"^(?:FAILED|ERROR) (\S+)", output, flags=re.M),
        "output": output,
    }


def _squash(text):
    return " ".join(str(text).split())


def match_evidence_lines(quotes, output, limit=4):
    """Keep only quotes that really occur in the test output.

    Returns the matching lines exactly as the output has them, in output
    order. Spacing differences are tolerated; different words are not.
    """
    real_lines = [line.rstrip() for line in output.splitlines() if line.strip()]
    wanted = [_squash(part) for quote in quotes for part in str(quote).splitlines()]
    picked = []
    for quote in wanted:
        if len(quote) < 4:
            continue
        for index, line in enumerate(real_lines):
            if quote in _squash(line) and index not in picked:
                picked.append(index)
                break
    return [real_lines[index] for index in sorted(picked)[:limit]]


def default_evidence_lines(checks, limit=4):
    """The excerpt the app picks by itself when it cannot use the model's quotes."""
    real_lines = [line.rstrip() for line in checks["output"].splitlines() if line.strip()]
    if checks["status"] == "did_not_run":
        return real_lines[-limit:]
    marked = [line for line in real_lines if line.startswith(("E  ", "FAILED", "ERROR"))][: limit - 1]
    last = [line for line in real_lines[-1:] if line not in marked]
    return marked + last


def _numbered(code):
    lines = code.rstrip("\n").split("\n")
    width = len(str(len(lines)))
    return "\n".join(f"{number:>{width}} | {line}" for number, line in enumerate(lines, 1))


def format_observation(tool, result):
    """Lay out a real tool result as readable text for the model. No value is changed."""
    if tool == "inspect_case":
        rules = "\n".join(f"{number}. {rule}" for number, rule in enumerate(result["requirements"], 1))
        return (
            f'<inspect_case_result case_id="{result["case_id"]}">\n'
            f"<requirements>\n{rules}\n</requirements>\n"
            f'<source_code line_numbers="added on the left">\n{_numbered(result["source_code"])}\n</source_code>\n'
            f'<test_code line_numbers="added on the left">\n{_numbered(result["test_code"])}\n</test_code>\n'
            "</inspect_case_result>"
        )
    facts = "\n".join(f"{key}: {value}" for key, value in result.items() if key != "output")
    return f"<run_checks_result>\n{facts}\n<output>\n{result.get('output', '')}\n</output>\n</run_checks_result>"


# --- Checking the model's final report -----------------------------------------


def parse_report(text):
    """Return (report, None), or (None, why) if the reply is not a usable report.

    Only the shape is checked here. Whether the report agrees with the
    evidence is checked by the controller, which holds the real tool results.
    """
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return None, "it was not valid JSON"
    if not isinstance(data, dict):
        return None, "it was not a JSON object"
    for name in _TEXT_FIELDS:
        if not isinstance(data.get(name), str) or not data[name].strip():
            return None, f"the field {name!r} is missing or empty"
    if data.get("test_status") not in TEST_STATUSES:
        return None, f"test_status must be one of {', '.join(TEST_STATUSES)}"
    if data.get("next_step_kind") not in NEXT_STEP_KINDS:
        return None, f"next_step_kind must be one of {', '.join(NEXT_STEP_KINDS)}"
    numbers = data.get("requirement_numbers")
    if not isinstance(numbers, list) or not all(type(number) is int for number in numbers):
        return None, "requirement_numbers must be a list of whole numbers"
    lines = data.get("evidence_lines")
    if not isinstance(lines, list) or not all(isinstance(line, str) for line in lines):
        return None, "evidence_lines must be a list of text lines"
    glossary = data.get("glossary")
    if not isinstance(glossary, list) or not all(
        isinstance(entry, dict) and isinstance(entry.get("term"), str) and isinstance(entry.get("meaning"), str)
        for entry in glossary
    ):
        return None, "glossary must be a list of {term, meaning} entries"
    report = {name: data[name].strip() for name in _TEXT_FIELDS}
    report.update(
        test_status=data["test_status"],
        next_step_kind=data["next_step_kind"],
        requirement_numbers=numbers,
        evidence_lines=lines,
        glossary=[{"term": entry["term"].strip(), "meaning": entry["meaning"].strip()} for entry in glossary],
    )
    return report, None


# --- The bounded loop ----------------------------------------------------------


def clean_request(text):
    """Trim the visitor's request, cap its length, and stop it closing its own tag."""
    text = re.sub(r"<\s*/?\s*visitor_request\s*>", "", str(text or ""), flags=re.I).strip()
    return text[:MAX_REQUEST_CHARS] or DEFAULT_REQUEST


def build_task_message(case_id, request):
    return (
        f"<selected_case>{case_id}</selected_case>\n"
        f"<visitor_request>\n{request}\n</visitor_request>\n"
        f"<limits>At most {MAX_TOOL_RUNS} tool runs and {MAX_MODEL_CALLS} replies from you "
        "in this investigation.</limits>"
    )


def run_investigation(case_id, request, session, *, tool_functions=None, on_event=None, clock=time.monotonic):
    """Run one investigation and return a JSON-serializable record of it.

    `session` is the model conversation (see model_client.ClaudeSession). Each
    call starts from an empty history and empty evidence, so nothing from an
    earlier case or request can leak into this one.
    """
    return _Investigation(case_id, request, session, tool_functions, on_event, clock).run()


class _Investigation:
    def __init__(self, case_id, request, session, tool_functions, on_event, clock):
        self.case_id = case_id
        self.request = clean_request(request)
        self.session = session
        self.tool_functions = tool_functions or TOOL_FUNCTIONS
        self.on_event = on_event or (lambda kind, payload: None)
        self.clock = clock
        self.model_calls = 0
        self.tool_runs = 0
        self.inspection = None  # set only by a real inspect_case result
        self.checks = None  # set only by a real run_checks result
        self.steps = []
        self.notes = []
        self.usage = {}
        self.report = None
        self.problem = None

    def run(self):
        started_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        started = self.clock()
        if self.case_id not in tools.CASES:
            self._stop(
                "invalid_case",
                "That is not one of the classroom cases",
                f"{self.case_id!r} is not supported, so nothing was run.",
                "Choose calculator, average, or task_counter.",
            )
        else:
            self.session.add_user_text(build_task_message(self.case_id, self.request))
            self._loop(started)
        return {
            "format": 1,
            "case_id": self.case_id,
            "request": self.request,
            "model": getattr(self.session, "model", "unknown"),
            "started_at": started_at,
            "duration_seconds": round(self.clock() - started, 1),
            "outcome": "report" if self.report else "stopped",
            "problem": self.problem,
            "limits": {"model_calls": MAX_MODEL_CALLS, "tool_runs": MAX_TOOL_RUNS},
            "used": {"model_calls": self.model_calls, "tool_runs": self.tool_runs},
            "usage": self.usage,
            "steps": self.steps,
            "notes": self.notes,
            "inspection": self.inspection,
            "checks": self.checks,
            "report": self.report,
        }

    def _loop(self, started):
        retried = False
        while self.model_calls < MAX_MODEL_CALLS and not self.report and not self.problem:
            time_left = RUN_DEADLINE_SECONDS - (self.clock() - started)
            if time_left <= 0:
                self._stop(
                    "run_timeout",
                    "The investigation took too long",
                    f"The app stops a run after {RUN_DEADLINE_SECONDS} seconds so that it can never hang.",
                    "Try again in a moment, or open a saved replay.",
                )
                return
            self.on_event("model_call", {"number": self.model_calls + 1})
            try:
                turn = self.session.next_turn(timeout=min(MODEL_CALL_TIMEOUT_SECONDS, max(time_left, 5)))
            except ModelServiceError as error:
                if error.sent:
                    self.model_calls += 1  # a failed call still counts, so the limit holds whatever happens
                if error.kind in RETRYABLE_KINDS and not retried and self.model_calls < MAX_MODEL_CALLS:
                    retried = True
                    self.notes.append(
                        f"Model call {self.model_calls} failed with a temporary service problem "
                        f"({error.title}). The app tried once more, which used another model call."
                    )
                    self.on_event("retry", {"number": self.model_calls})
                    time.sleep(RETRY_PAUSE_SECONDS)
                    continue
                self._stop(error.kind, error.title, error.detail, error.advice, error.technical)
                return
            self.model_calls += 1
            for name, amount in turn.usage.items():
                self.usage[name] = self.usage.get(name, 0) + (amount or 0)
            if turn.stop_reason == "refusal":
                self._stop(
                    "refusal",
                    "The AI model declined to answer this request",
                    "The model stopped without choosing an action or writing a report.",
                    "Rephrase the request so that it is about the selected classroom program, then run again.",
                )
            elif turn.stop_reason == "max_tokens":
                # A cut-off reply may hold half an action. Never act on it.
                self._stop(
                    "cut_off",
                    "The AI model's reply was cut off",
                    "The reply hit the length limit before it was complete, so the app did not act on it.",
                    "Run again. If it keeps happening, shorten the request.",
                )
            elif turn.tool_calls:
                self._handle_tool_calls(turn.tool_calls)
            else:
                self._handle_final(turn.text)
        if not self.report and not self.problem:
            self._stop(
                "out_of_steps",
                "Pip ran out of steps before finishing a report",
                f"A run may use at most {MAX_MODEL_CALLS} model calls and {MAX_TOOL_RUNS} tool runs. "
                "The limit was reached without a report that the app could accept.",
                "Run again, or simplify the request.",
            )

    # -- actions ---------------------------------------------------------------

    def _handle_tool_calls(self, calls):
        results = []
        for call in calls:
            step, observation, is_error = self._handle_tool_call(call)
            self._add_step(step)
            results.append({"tool_use_id": call.id, "content": observation, "is_error": is_error})
        note = self._budget_note()
        for result in results:
            result["content"] += "\n" + note
        self.session.add_tool_results(results)

    def _handle_tool_call(self, call):
        arguments = call.arguments if isinstance(call.arguments, dict) else {}
        case_id = arguments.get("case_id")
        step = {
            "model_call": self.model_calls,
            "action": str(call.name),
            "case_id": case_id if isinstance(case_id, str) else None,
            "reason": _squash(arguments.get("reason") or "")[:400],
            "detail": None,
        }
        why_not = self._why_not_allowed(call.name, call.arguments)
        if why_not:
            step.update(status="rejected", result=f"Nothing was run. {why_not}")
            return step, f"Action rejected; nothing was run. {why_not}", True

        self.tool_runs += 1
        try:
            result = self.tool_functions[call.name](case_id)
            observation = format_observation(call.name, result)
            summary = self._keep_evidence(call.name, result)
        except Exception as error:  # a broken tool must not crash the page or pass as a finding
            problem = f"The tool could not run: {type(error).__name__}: {error}"
            if call.name == "run_checks" and (not self.checks or self.checks["status"] == "did_not_run"):
                self.checks = read_check_result({"status": "tool_error", "output": problem})
            step.update(status="failed", result=problem + " This is a tool problem, not a test result.")
            return step, problem + " This is a tool problem, not a finding about the program.", True
        step.update(status="executed", result=summary, detail=result)
        return step, observation, False

    def _why_not_allowed(self, name, arguments):
        if name not in self.tool_functions:
            return f"There is no tool named {name!r}. The tools are inspect_case and run_checks."
        if not isinstance(arguments, dict) or not isinstance(arguments.get("case_id"), str):
            return "The action was malformed: it needs a case_id written as text."
        case_id = arguments["case_id"]
        if case_id not in tools.CASES:
            return f"{case_id!r} is not a classroom case. Choose calculator, average, or task_counter."
        if case_id != self.case_id:
            return (
                f"This run is locked to the case the visitor selected, {self.case_id!r}, "
                f"so {case_id!r} cannot be used."
            )
        if self.tool_runs >= MAX_TOOL_RUNS:
            return f"All {MAX_TOOL_RUNS} tool runs are used. Write the report from the evidence you already have."
        return None

    def _keep_evidence(self, name, result):
        """Store what a real tool result shows and return a one-line summary for the trace."""
        if name == "inspect_case":
            case = tools.CASES[self.case_id]
            self.inspection = {
                "requirements": list(result["requirements"]),
                "source_path": case["source"],
                "tests_path": case["tests"],
            }
            test_count = len(re.findall(r"^def test_", result["test_code"], flags=re.M))
            return (
                f"Returned {len(result['requirements'])} written requirements, the source code "
                f"({len(result['source_code'].splitlines())} lines) and the supplied tests ({test_count} tests)."
            )
        reading = read_check_result(result)
        if reading["status"] != "did_not_run" or not self.checks or self.checks["status"] == "did_not_run":
            self.checks = reading  # keep the latest run that produced a real test result
        code = "none" if reading["exit_code"] is None else reading["exit_code"]
        return f"{reading['headline']} (tool status: {reading['tool_status']}, exit code: {code})"

    def _handle_final(self, text):
        draft, shape_problem = parse_report(text)
        if shape_problem:
            why = f"the reply could not be used as a report: {shape_problem}"
            fix = "Send the report again as one JSON object with every agreed field."
        else:
            why, fix = self._why_not_accepted(draft)
        if why:
            step = {
                "model_call": self.model_calls,
                "action": "final_report",
                "case_id": self.case_id,
                "reason": "",
                "status": "sent_back",
                "result": f"The app did not accept the report because {why}.",
                "detail": None,
            }
            self._add_step(step)
            if self.model_calls < MAX_MODEL_CALLS:
                self.session.add_user_text(
                    f"The application could not accept that report because {why}. {fix}\n{self._budget_note()}"
                )
            return

        quoted = match_evidence_lines(draft["evidence_lines"], self.checks["output"])
        rule_count = len(self.inspection["requirements"])
        numbers = [n for n in dict.fromkeys(draft["requirement_numbers"]) if 1 <= n <= rule_count]
        self.report = {
            **draft,
            "requirement_numbers": numbers[:3],
            "evidence_lines": quoted or default_evidence_lines(self.checks),
            "evidence_lines_chosen_by": "model" if quoted else "app",
            "glossary": draft["glossary"][:4],
        }
        if quoted:
            lines_note = f"{len(quoted)} quoted line(s) were found word for word in the real test output."
        else:
            lines_note = "Pip's quoted lines were not found in the real test output, so the app picked the excerpt."
        self._add_step(
            {
                "model_call": self.model_calls,
                "action": "final_report",
                "case_id": self.case_id,
                "reason": "",
                "status": "accepted",
                "result": "The app checked the report against the evidence: Pip's test status "
                f"({draft['test_status']}) matches the real test result, and {lines_note}",
                "detail": None,
            }
        )

    def _why_not_accepted(self, draft):
        missing = []
        if not self.inspection:
            missing.append("inspect_case has not returned the requirements, code and tests")
        if not self.checks:
            missing.append("run_checks has not been run, so there is no test evidence")
        if missing:
            return (
                "evidence is still missing: " + " and ".join(missing),
                "Gather the missing evidence with the tools, read the result, then send the report.",
            )
        if draft["test_status"] != self.checks["status"]:
            return (
                f"it says test_status is {draft['test_status']!r}, but the real run_checks result reads as "
                f"{self.checks['status']!r} ({self.checks['headline']})",
                "Re-read the run_checks output in this conversation and send a corrected report.",
            )
        rule_count = len(self.inspection["requirements"])
        if not any(1 <= number <= rule_count for number in draft["requirement_numbers"]):
            return (
                f"requirement_numbers does not name any of the {rule_count} written requirements",
                f"Send the report again with the number (1 to {rule_count}) of the most relevant requirement.",
            )
        return None, None

    # -- bookkeeping -------------------------------------------------------------

    def _budget_note(self):
        calls_left = MAX_MODEL_CALLS - self.model_calls
        note = (
            f"<run_status>Tool runs left: {MAX_TOOL_RUNS - self.tool_runs} of {MAX_TOOL_RUNS}. "
            f"Replies left: {calls_left} of {MAX_MODEL_CALLS}."
        )
        if calls_left == 1:
            note += " Your next reply is the last one, so it must be the final report."
        return note + "</run_status>"

    def _add_step(self, step):
        calls_left = MAX_MODEL_CALLS - self.model_calls
        left = (
            f"Left: {MAX_TOOL_RUNS - self.tool_runs} of {MAX_TOOL_RUNS} tool runs, "
            f"{calls_left} of {MAX_MODEL_CALLS} model calls."
        )
        if step["status"] == "accepted":
            step["next"] = "The run ends here and the report is shown below."
        elif calls_left == 0:
            step["next"] = "No model calls are left, so the run stops here without a report."
        elif step["status"] == "executed":
            step["next"] = f"The app sent this result back to Pip, who reads it and chooses the next action. {left}"
        else:
            step["next"] = f"The app told Pip what was wrong, and Pip must choose again. {left}"
        step["number"] = len(self.steps) + 1
        self.steps.append(step)
        self.on_event("step", step)

    def _stop(self, kind, title, detail, advice, technical=""):
        self.problem = {"kind": kind, "title": title, "detail": detail, "advice": advice, "technical": technical}
