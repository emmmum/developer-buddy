"""Detective Pip · Bug Detective: the Streamlit page.

    streamlit run app.py

This file only draws the page and remembers what the visitor has on screen.
The bounded agent loop is in agent.py, the model integration is in
model_client.py, and the two supplied tools are in tools.py.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from collections import deque
from datetime import datetime
from pathlib import Path

import streamlit as st

import agent
import model_client

SAVED_RUNS = Path(__file__).resolve().parent / "saved_runs"

ABOUT = (
    "Detective Pip explains why a small classroom Python program passes or fails the unit tests that "
    "come with it; Pip does not write new tests and does not change any code. "
    "Pip reads the program's written requirements and code, runs those ready-made tests for real, and "
    "writes a short case report: what the tests showed, the likely cause, and one idea for you to try."
)
CASES = {
    "calculator": "calculator · a small Calculator class that adds, subtracts, multiplies and divides",
    "task_counter": "task_counter · counts the finished tasks in a to-do list",
    "average": "average · the mean of a list of numbers (extra case)",
}
LIVE, REPLAY = "🔎 Investigate live", "⏪ Replay a saved run"

# A public demo spends its owner's AI credit, so live runs are rationed.
RUNS_PER_SESSION = 10
RUNS_PER_HOUR = 30  # all visitors together
RUNS_PER_DAY = 100

STEP_BADGES = {
    "executed": ":green-badge[ran]",
    "rejected": ":orange-badge[rejected · nothing ran]",
    "failed": ":red-badge[tool error]",
    "sent_back": ":orange-badge[sent back by the app]",
    "accepted": ":green-badge[accepted]",
}
# What the app says about the finding. It follows the real test status, never the model's wording.
FINDING_TAGS = {
    "some_failed": (
        ":red-badge[Backed by a failing test]",
        "The failing test is a fact. The cause Pip names is Pip's reading of the code; nobody has changed "
        "the code or run the tests again to confirm it.",
    ),
    "all_passed": (
        ":green-badge[Supplied checks passed · no defect confirmed]",
        "Passing tests show that the program works for the inputs they try. They do not prove it has no bugs.",
    ),
    "did_not_run": (
        ":orange-badge[Tests did not run · nothing confirmed]",
        "The tests did not run, so this says nothing about whether the program works.",
    ),
}
NEXT_STEP_KINDS = {
    "behavior_change": ("Behavior change", "it would change what the program returns or raises"),
    "refactoring": ("Refactoring", "it would tidy the code and leave every result the same"),
    "add_tests": ("Add tests", "it would check a situation the supplied tests do not cover"),
    "fix_test_setup": ("Fix the test setup", "the tests have to run before anything can be concluded"),
    "no_change_needed": ("No change needed", "the evidence does not call for a change"),
}


# --- Small helpers ---------------------------------------------------------------


def get_setting(name, default=""):
    """Read a setting from the app's Secrets (Streamlit Community Cloud) or from the environment."""
    try:
        value = st.secrets[name]
    except Exception:  # no secrets file, or no such entry: both simply mean "not set here"
        value = None
    return str(value or os.environ.get(name) or default).strip()


def plain(text):
    """Escape Markdown so that words from the model or a tool appear exactly as written.

    Only `code in backticks` is kept as formatting.
    """
    parts = re.split(r"(`[^`]+`)", " ".join(str(text).split()))
    return "".join(
        part if index % 2 else re.sub(r"([\\`*_{}\[\]<>#$~|:])", r"\\\1", part) for index, part in enumerate(parts)
    )


def when(record):
    return datetime.fromisoformat(record["started_at"]).strftime("%d %b %Y, %H:%M UTC")


def load_saved_runs():
    """The recorded runs in saved_runs/, by file name. A file that is not a complete record is left out."""
    runs = {}
    for path in sorted(SAVED_RUNS.glob("*.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            if record["format"] == 1 and record["outcome"] == "report" and record["saved"]["title"]:
                runs[path.stem] = record
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return runs


# --- Rationing live runs ---------------------------------------------------------


@st.cache_resource
def live_run_log():
    """Start times of recent live runs, shared by every visitor of this app process."""
    return {"lock": threading.Lock(), "times": deque()}


def reserve_shared_run(times, now):
    """Add one live run to the shared log, unless the hourly or daily limit is reached."""
    while times and now - times[0] >= 86400:
        times.popleft()
    last_hour = sum(1 for moment in times if now - moment < 3600)
    if len(times) >= RUNS_PER_DAY or last_hour >= RUNS_PER_HOUR:
        return False
    times.append(now)
    return True


def claim_live_run():
    """Reserve one live run. Returns None, or the problem to show when no live run is available."""
    if st.session_state.runs_started >= RUNS_PER_SESSION:
        reason = f"This browser session has used its {RUNS_PER_SESSION} live runs."
    else:
        log = live_run_log()
        with log["lock"]:
            reserved = reserve_shared_run(log["times"], time.time())
        if reserved:
            st.session_state.runs_started += 1
            return None
        reason = "Visitors have used all the live runs this demo allows for now."
    return {
        "title": "Live runs are paused",
        "detail": f"{reason} Nothing was sent to the AI model and nothing was investigated. The limit "
        "protects the app owner's AI credit. It says nothing about the classroom program.",
        "advice": f"Try again later. {model_client.REPLAY_HINT}",
        "technical": "",
    }


# --- Starting, running and clearing ----------------------------------------------


def start_state():
    defaults = {
        "mode": LIVE,
        "case_id": next(iter(CASES)),
        "request": agent.DEFAULT_REQUEST,
        "view": None,  # what is on screen: a live run, a cached copy of one, or a notice
        "cache": {},  # finished live runs of this browser session, by (case, request, model)
        "runs_started": 0,
    }
    for name, value in defaults.items():
        st.session_state.setdefault(name, value)


def request_run(force=False):
    st.session_state.pending = {
        "case_id": st.session_state.case_id,
        "request": st.session_state.request,
        "force": force,
    }


def reset():
    """Back to a clean page: no result, no cached copies, the default program and request."""
    st.session_state.case_id = next(iter(CASES))
    st.session_state.request = agent.DEFAULT_REQUEST
    st.session_state.view = None
    st.session_state.cache = {}
    st.session_state.reset_done = True


def clear_result():
    st.session_state.view = None


def open_replay():
    st.session_state.mode = REPLAY


def start(pending):
    """Answer a click on 'Run my buddy': reuse this session's identical run, or do a live one."""
    api_key = ""
    try:
        case_id, request = pending["case_id"], agent.clean_request(pending["request"])
        api_key = get_setting("ANTHROPIC_API_KEY")
        model = get_setting("ANTHROPIC_MODEL", model_client.DEFAULT_MODEL)
        cache_key = (case_id, " ".join(request.split()), model)
        cached = st.session_state.cache.get(cache_key)
        if cached and not pending["force"]:
            return {"source": "cache", "record": cached}
        # Without a key nothing can be sent, so that attempt does not use up a live run.
        problem = claim_live_run() if api_key else None
        if problem:
            return {"source": "notice", "problem": problem}
        record = run_live(case_id, request, api_key, model)
        if record["outcome"] == "report":
            st.session_state.cache[cache_key] = record
        return {"source": "live", "record": record}
    except Exception as error:  # a bug in this app must look like one, never like a finding
        return {
            "source": "notice",
            "problem": {
                "title": "The app hit an unexpected error",
                "detail": "Something went wrong inside this app, so the investigation did not finish. "
                "That is a bug in the app, not a finding about the classroom program.",
                "advice": f"Run again in a moment. {model_client.REPLAY_HINT}",
                "technical": model_client.redact(f"{type(error).__name__}: {error}", api_key)[:300],
            },
        }


def run_live(case_id, request, api_key, model):
    """Run one investigation with the real model, showing each step as it happens."""
    session = model_client.ClaudeSession(api_key, model)
    with st.status("Pip is opening the case file…", expanded=True) as status:

        def show(kind, payload):
            if kind == "model_call":
                label = f"Pip is thinking… (model call {payload['number']} of {agent.MAX_MODEL_CALLS})"
                status.update(label=label, expanded=True)  # without expanded=True the box folds shut
            elif kind == "retry":
                status.write("The AI service had a temporary problem. Trying once more…")
            else:
                status.write(f"{step_title(payload)} → {plain(payload['result'])}")

        return agent.run_investigation(case_id, request, session, on_event=show)


# --- Showing a run ---------------------------------------------------------------


def step_title(step):
    if step["action"] == "final_report":
        action = "write the final report"
    else:
        call = f'{step["action"]}("{step["case_id"]}")' if step["case_id"] else str(step["action"])
        action = "`" + call.replace("`", "'") + "`"
    return f"**Step {step['number']} · Action:** {action} {STEP_BADGES[step['status']]}"


def show_problem(problem, offer_replay=False):
    st.error(f"{plain(problem['detail'])}\n\n{plain(problem['advice'])}", title=problem["title"], icon="🚧")
    if problem.get("technical"):
        st.caption(f"Technical detail for the app owner: {plain(problem['technical'])}")
    if offer_replay and load_saved_runs():
        st.button("Open a saved replay instead", on_click=open_replay)


def show_tool_result(step):
    result = step["detail"]
    if step["action"] == "inspect_case":
        rules = "\n".join(f"{number}. {plain(rule)}" for number, rule in enumerate(result["requirements"], 1))
        st.markdown(f"**Written requirements**\n\n{rules}")
        st.markdown("**Source code**")
        st.code(result["source_code"], language="python", line_numbers=True)
        st.markdown("**Supplied tests**")
        st.code(result["test_code"], language="python", line_numbers=True)
    else:
        facts = [f"{name}: `{result[name]}`" for name in ("status", "exit_code", "command") if name in result]
        st.markdown(" · ".join(facts))
        st.code(result.get("output") or "(no output)", language=None)


def show_trace(record):
    st.subheader("Activity trace", anchor=False)
    if record["steps"]:
        st.caption(
            "Each step is one decision by Pip (the AI model). The app ran the chosen tool and gave Pip the real "
            "result before Pip decided again."
        )
    else:
        st.caption("No action was taken in this run.")
    for step in record["steps"]:
        with st.container(border=True):
            st.markdown(step_title(step))
            if step["reason"]:
                st.markdown(f"**Reason** (in Pip's words): {plain(step['reason'])}")
            label = "App check" if step["action"] == "final_report" else "Tool result"
            st.markdown(f"**{label}:** {plain(step['result'])}")
            if step["detail"]:
                with st.expander("See the full tool result"):
                    show_tool_result(step)
            st.markdown(f"**Next:** {plain(step['next'])}")
    for note in record["notes"]:
        st.caption(plain(note))


def show_report(record):
    report, checks, inspection = record["report"], record["checks"], record["inspection"]
    st.subheader("📁 Case report", anchor=False)
    with st.chat_message("assistant", avatar="🕵️"):
        st.markdown(plain(report["answer"]))
    st.caption(
        ":blue-badge[Observed] marks what the tools returned. :orange-badge[Suggestion] marks Pip's ideas, "
        "which nobody has tested. Lines that start with 🕵️ are explanations written by Pip, the AI model."
    )

    st.markdown("#### 1 · The case and the requirement that matters")
    st.markdown(
        f"Program `{record['case_id']}`: code in `{inspection['source_path']}`, "
        f"tests in `{inspection['tests_path']}`."
    )
    for number in report["requirement_numbers"]:
        st.markdown(f"> **Requirement {number}, as written:** {plain(inspection['requirements'][number - 1])}")
    st.markdown(f"🕵️ {plain(report['requirement_meaning'])}")

    st.markdown("#### 2 · What the tests showed :blue-badge[Observed]")
    box, icon = {
        "all_passed": (st.success, "✅"),
        "some_failed": (st.error, "❌"),
        "did_not_run": (st.warning, "⚠️"),
    }[checks["status"]]
    box(checks["headline"], icon=icon)
    st.code("\n".join(report["evidence_lines"]), language=None, wrap_lines=True)
    command = f"`{checks['command']}`" if checks["command"] else "the supplied tests"
    exit_code = "no exit code" if checks["exit_code"] is None else f"exit code {checks['exit_code']}"
    if report["evidence_lines_chosen_by"] == "model":
        chosen = "Pip picked these lines, and the app found each one word for word in the real output."
    else:
        chosen = "The app picked these lines from the real output."
    st.caption(f"An excerpt of the real output of {command} ({exit_code}). {chosen}")
    st.markdown(f"🕵️ {plain(report['evidence_meaning'])}")
    with st.expander("See the full test output"):
        st.code(checks["output"] or "(no output)", language=None)

    tag, meaning = FINDING_TAGS[checks["status"]]
    st.markdown(f"#### 3 · The most important finding {tag}")
    st.markdown(f"🕵️ {plain(report['finding'])}")
    st.caption(meaning)

    st.markdown("#### 4 · Suggested next step, and one limitation :orange-badge[Suggestion]")
    kind, effect = NEXT_STEP_KINDS[report["next_step_kind"]]
    with st.container(border=True):
        st.markdown(f"**Pip suggests · {kind}** ({effect})")
        st.markdown(f"🕵️ {plain(report['next_step'])}")
        st.caption("This is an idea to try. Pip has not changed any code, and nobody has tested this change.")
    st.markdown(f"**Yours to decide:** {plain(report['developer_decision'])}")
    st.markdown(f"**One limitation:** {plain(report['limitation'])}")

    if report["glossary"]:
        terms = ", ".join(plain(entry["term"]) for entry in report["glossary"])
        with st.expander(f"Words explained: {terms}"):
            for entry in report["glossary"]:
                st.markdown(f"**{plain(entry['term'])}** · {plain(entry['meaning'])}")


def show_run(record, offer_replay=False):
    """Draw one run record. Live runs, cached copies and replays all use this."""
    st.caption(f"Program: `{record['case_id']}` · Request: “{plain(record['request'])}”")
    if record["problem"]:
        show_problem(record["problem"], offer_replay)
        if record["steps"]:
            st.caption(
                "The steps below are real and happened before the run stopped. There is no report, "
                "so nothing here is a conclusion."
            )
    show_trace(record)
    if record["report"]:
        show_report(record)

    used, limits, usage = record["used"], record["limits"], record["usage"]
    tokens_in = sum(
        usage.get(name, 0) for name in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")
    )
    st.divider()
    st.caption(
        f"Model calls: {used['model_calls']} of {limits['model_calls']} · "
        f"Tool runs: {used['tool_runs']} of {limits['tool_runs']} · Model: `{record['model']}` · "
        f"Time: {record['duration_seconds']} s · Tokens: {tokens_in:,} in, {usage.get('output_tokens', 0):,} out"
    )
    st.download_button(
        "Download this run (JSON)",
        data=json.dumps(record, indent=2, ensure_ascii=False),
        file_name=f"pip_{record['case_id']}_{record['started_at'][:19].replace(':', '')}.json",
        mime="application/json",
        on_click="ignore",
    )


# --- The two pages ---------------------------------------------------------------


def how_pip_works():
    with st.expander("How Pip works, and what the limits are"):
        st.markdown(
            f"""
- Pip is an AI model (Claude, made by Anthropic) playing a bug detective. Pip chooses each action and
  writes each explanation. This app runs the chosen tool and hands Pip the real result.
- Pip has two tools. `inspect_case` reads a program's written requirements, its code and its tests.
  `run_checks` runs the supplied tests and returns their real output.
- One investigation may use at most {agent.MAX_MODEL_CALLS} model calls and {agent.MAX_TOOL_RUNS} tool runs.
  A report is shown only after both tools have returned real results, and the app compares Pip's test
  status with the real one.
- Only the bundled classroom programs are ever run. Nothing you type is executed. Your request is sent
  to the AI model as text, so do not put anything private in it.
- Pip never edits code. A suggestion is an idea to try, not a tested fix.
- This is a small public demo, so each browser session gets {RUNS_PER_SESSION} live runs.

**Words this page uses**

- **Requirement** · a written rule that says what the program must do.
- **Test** · a small piece of code that runs the program and checks one result.
- **pytest** · the tool that runs the tests and prints what happened.
- **Exit code** · the number a program hands back when it ends. For pytest, 0 means every test passed.
- **Model call** · one question to the AI model and its reply.
"""
        )


def live_page(pending):
    running = pending is not None
    st.selectbox(
        "1 · Choose a classroom program",
        list(CASES),
        format_func=CASES.get,
        key="case_id",
        on_change=clear_result,
        disabled=running,
        persist_state="session",
    )
    st.text_area(
        "2 · What should Pip look into?",
        key="request",
        max_chars=agent.MAX_REQUEST_CHARS,
        height=80,
        help="You can change this. Pip only investigates the selected program and never runs code you type.",
        disabled=running,
        persist_state="session",
    )
    with st.container(horizontal=True):
        st.button("Run my buddy", type="primary", on_click=request_run, disabled=running)
        st.button(
            "Reset",
            on_click=reset,
            disabled=running,
            help="Clear the result and this session's saved copies, and restore the default program and request.",
        )
    how_pip_works()

    if running:
        # Streamlit's own Stop button would cut the run off halfway and leave this page with its buttons
        # switched off. A run is short and bounded, so that button is hidden until the run has ended.
        st.html("<style>[data-testid='stStatusWidget'] { display: none; }</style>")
        st.session_state.view = start(pending)
        st.rerun()

    view = st.session_state.view
    if view is None:
        st.caption("Nothing has been investigated yet. Choose a program and press **Run my buddy**.")
        return
    st.divider()
    if view["source"] == "notice":
        show_problem(view["problem"], offer_replay=True)
        return
    record = view["record"]
    if view["source"] == "cache":
        st.info(
            f"**Cached copy** of your live run from {when(record)}. The program and the request are the "
            "same, so no new model call was made.",
            icon="📦",
        )
        st.button("Run again live", on_click=request_run, kwargs={"force": True})
    elif record["report"]:
        st.success(
            f"**Live run** · started {when(record)}. Pip (the AI model) chose every action below during this run.",
            icon="🟢",
        )
    show_run(record, offer_replay=True)


def replay_page():
    st.markdown(
        "Each saved run is the unedited record of a real investigation that Pip did earlier with the live "
        "AI model. While you look at a replay, nothing is sent to the model and no test is run."
    )
    runs = load_saved_runs()
    if not runs:
        st.info("No saved runs are bundled with this copy of the app.")
        return
    name = st.selectbox(
        "Saved run",
        list(runs),
        format_func=lambda name: runs[name]["saved"]["title"],
        key="replay_choice",
        persist_state="session",
    )
    record = runs[name]
    label = f"**REPLAY of a saved run** · recorded {when(record)} with `{record['model']}` · not a fresh run"
    st.warning(label, icon="⏪")
    if record["saved"].get("note"):
        # The title and this note are the only parts of a saved run that a person wrote.
        st.markdown(f"**Developers' note, added after reading this run:** {plain(record['saved']['note'])}")
    show_run(record)
    st.warning(label, icon="⏪")


def main():
    st.set_page_config(page_title="Detective Pip · Bug Detective", page_icon="🕵️", layout="centered")
    start_state()
    pending = st.session_state.pop("pending", None)
    if st.session_state.pop("reset_done", False):
        st.toast("Reset done: the result and this session's saved copies were cleared.")

    st.title("🕵️ Detective Pip", anchor=False)
    st.caption("Bug Detective · an AI buddy for beginner programmers")
    st.markdown(ABOUT)
    st.segmented_control(
        "Mode", [LIVE, REPLAY], key="mode", required=True, disabled=pending is not None, label_visibility="collapsed"
    )
    if st.session_state.mode == REPLAY:
        replay_page()
    else:
        live_page(pending)


if __name__ == "__main__":
    main()
