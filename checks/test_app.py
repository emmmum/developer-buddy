"""Checks for the page in app.py, driven by Streamlit's own test tool (AppTest).

The page gets its own Secrets with a made-up key, and the model is either the
scripted stand-in or the real session on top of the fake client, so no check
here reaches the model service. The tools are the real supplied tools unless a
check replaces one to simulate a failure.
"""

import json
import re
from collections import deque
from pathlib import Path
from types import SimpleNamespace

import anthropic
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import agent
import app
import model_client
import tools
from fake_api import FAKE_KEY, REQUEST, report_reply, status_error, tool_reply
from scripted_model import CALCULATOR_REPORT, TASK_COUNTER_REPORT, ScriptedSession, ask, report

APP_FILE = str(Path(app.__file__).resolve())
TEXT_KINDS = ("title", "subheader", "caption", "markdown", "success", "info", "warning", "error", "code")


def calculator_script():
    return [ask("inspect_case"), ask("run_checks"), report()]


def task_counter_script():
    return [ask("inspect_case", "task_counter"), ask("run_checks", "task_counter"), report(TASK_COUNTER_REPORT)]


@pytest.fixture(autouse=True)
def fresh_run_log():
    """The log of live runs is shared by every visitor, so each check starts with an empty one."""
    st.cache_resource.clear()
    yield
    st.cache_resource.clear()


@pytest.fixture
def stand_in(monkeypatch):
    """Give the page scripted model sessions instead of real ones, and remember each one it asks for."""
    stage = SimpleNamespace(sessions=[], script=calculator_script)

    def make_session(api_key, model):
        session = ScriptedSession(*stage.script())
        session.api_key, session.model = api_key, model
        stage.sessions.append(session)
        return session

    monkeypatch.setattr(model_client, "ClaudeSession", make_session)
    return stage


def open_page(key=FAKE_KEY):
    """A new browser session. AppTest only swaps in its own Secrets when it is given at least one."""
    page = AppTest.from_file(APP_FILE, default_timeout=30)
    page.secrets["USED_BY"] = "checks"
    if key:
        page.secrets["ANTHROPIC_API_KEY"] = key
    page.run()
    assert not page.exception
    return page


def press(page, label):
    next(button for button in page.button if button.label == label).click().run()
    assert not page.exception
    return page


def words(page):
    """Everything the page says, as one string."""
    parts = []
    for kind in TEXT_KINDS:
        for element in page.get(kind):
            parts.extend([getattr(element.proto, "title", ""), str(element.value)])
    parts.extend(expander.label for expander in page.expander)
    return "\n".join(part for part in parts if part)


def titles(alerts):
    return [alert.proto.title for alert in alerts]


# --- The home page ---------------------------------------------------------------


def test_home_page_has_the_description_the_selector_the_request_box_and_both_buttons(stand_in):
    page = open_page()

    assert [title.value for title in page.title] == ["🕵️ Detective Pip"]
    assert app.ABOUT in words(page)
    assert len(re.findall(r"[.!?](?:\s|$)", app.ABOUT)) == 2  # the description is two sentences
    program = page.selectbox(key="case_id")
    assert program.value == "calculator"
    assert [option.split(" · ")[0] for option in program.options] == ["calculator", "task_counter", "average"]
    assert page.text_area(key="request").value == agent.DEFAULT_REQUEST
    assert [button.label for button in page.button] == ["Run my buddy", "Reset"]
    assert "Nothing has been investigated yet" in words(page)
    assert stand_in.sessions == []  # opening the page starts no model conversation


def test_page_has_a_label_for_everything_the_controller_can_report():
    assert set(app.NEXT_STEP_KINDS) == set(agent.NEXT_STEP_KINDS)
    assert set(app.FINDING_TAGS) == set(agent.TEST_STATUSES)
    assert set(app.CASES) <= set(tools.CASES)
    assert list(app.CASES)[:2] == ["calculator", "task_counter"]  # the two required programs come first


# --- A live run ------------------------------------------------------------------


def test_a_run_shows_the_trace_and_the_four_part_report_and_is_labeled_live(stand_in):
    page = press(open_page(), "Run my buddy")
    said = words(page)

    assert [(session.api_key, session.model) for session in stand_in.sessions] == [(FAKE_KEY, model_client.DEFAULT_MODEL)]
    assert [banner.value.split(" · ")[0] for banner in page.success] == ["**Live run**"]
    assert not page.info and not page.warning  # no "cached" and no "replay" label on a fresh run
    for expected in (
        '**Step 1 · Action:** `inspect_case("calculator")` :green-badge[ran]',
        "**Reason** (in Pip's words): I want to see this before I decide.",
        "**Tool result:** Returned 5 written requirements",
        '**Step 2 · Action:** `run_checks("calculator")` :green-badge[ran]',
        "**Tool result:** 1 of 7 supplied tests failed (6 passed).",
        "**Step 3 · Action:** write the final report :green-badge[accepted]",
        "#### 1 · The case and the requirement that matters",
        "#### 2 · What the tests showed :blue-badge[Observed]",
        "#### 3 · The most important finding :red-badge[Backed by a failing test]",
        "#### 4 · Suggested next step, and one limitation :orange-badge[Suggestion]",
        "**Pip suggests · Behavior change** (it would change what the program returns or raises)",
        "**Yours to decide:**",
        "**One limitation:**",
        "Model calls: 3 of 5 · Tool runs: 2 of 4",
    ):
        assert expected in said
    assert said.count("**Next:**") == 3  # every step says what happens next
    assert [button.label for button in page.get("download_button")] == ["Download this run (JSON)"]


def test_report_quotes_the_requirement_and_the_test_output_from_the_real_tools(stand_in):
    page = press(open_page(), "Run my buddy")
    said = words(page)

    requirement = tools.inspect_case("calculator")["requirements"][2]
    assert f"> **Requirement 3, as written:** {app.plain(requirement)}" in said
    assert [alert.value for alert in page.error] == ["1 of 7 supplied tests failed (6 passed)."]
    excerpt = next(code.value for code in page.code if code.value.startswith("E   assert 3 == 3.5"))
    real_output = stand_in.sessions[0].tool_messages()[1]  # what run_checks returned and the model was sent
    for line in excerpt.splitlines():
        assert line in real_output


def test_passing_tests_are_reported_as_passed_and_not_as_proof(stand_in):
    stand_in.script = task_counter_script
    page = open_page()
    page.selectbox(key="case_id").select("task_counter").run()
    press(page, "Run my buddy")
    said = words(page)

    assert [alert.value for alert in page.success][1:] == ["All 3 supplied tests passed."]
    assert not page.error
    assert "#### 3 · The most important finding :green-badge[Supplied checks passed · no defect confirmed]" in said
    assert "They do not prove it has no bugs." in said
    assert "**Pip suggests · Add tests**" in said


def test_a_test_run_that_timed_out_is_shown_as_not_run_and_never_as_a_defect(stand_in, monkeypatch):
    timed_out = {"case_id": "calculator", "status": "timeout", "output": "Test run timed out."}
    monkeypatch.setitem(agent.TOOL_FUNCTIONS, "run_checks", lambda case_id: timed_out)
    did_not_run = report(test_status="did_not_run", evidence_lines=["Test run timed out."], next_step_kind="fix_test_setup")
    stand_in.script = lambda: [ask("inspect_case"), ask("run_checks"), did_not_run]
    page = press(open_page(), "Run my buddy")
    said = words(page)

    assert [alert.value for alert in page.warning] == ["The test run timed out before it finished, so there is no test result."]
    assert not page.error
    assert "#### 3 · The most important finding :orange-badge[Tests did not run · nothing confirmed]" in said
    assert "The tests did not run, so this says nothing about whether the program works." in said
    assert "Backed by a failing test" not in said and "Supplied checks passed" not in said


def test_rejected_actions_and_a_corrected_report_stay_visible_in_the_trace(stand_in):
    stand_in.script = lambda: [
        ask("run_checks", "average"),  # not the selected program
        ask("inspect_case"),
        ask("run_checks"),
        report(test_status="all_passed"),  # contradicts the real result
        report(),
    ]
    page = press(open_page(), "Run my buddy")
    said = words(page)

    assert '**Step 1 · Action:** `run_checks("average")` :orange-badge[rejected · nothing ran]' in said
    assert "**Step 4 · Action:** write the final report :orange-badge[sent back by the app]" in said
    assert "**Step 5 · Action:** write the final report :green-badge[accepted]" in said
    assert "Model calls: 5 of 5 · Tool runs: 2 of 4" in said
    assert "Backed by a failing test" in said  # the page follows the real status


def test_the_page_the_controller_and_the_real_session_work_together(fake_service):
    fake_service.replies = [tool_reply("inspect_case", "toolu_1"), tool_reply("run_checks", "toolu_2"), report_reply(CALCULATOR_REPORT)]
    page = press(open_page(), "Run my buddy")

    assert fake_service.client_options == [{"api_key": FAKE_KEY, "max_retries": 0}]
    assert len(fake_service.requests) == 3
    results_sent = [message["content"][0] for message in fake_service.requests[2]["messages"][2::2]]
    assert [result["tool_use_id"] for result in results_sent] == ["toolu_1", "toolu_2"]
    assert "1 failed, 6 passed" in results_sent[1]["content"]  # the real output reached the model before its report
    assert len(page.success) == 1 and "Model calls: 3 of 5 · Tool runs: 2 of 4" in words(page)


# --- Repeated requests, other programs, Reset ------------------------------------


def test_an_identical_request_is_answered_from_this_sessions_cache_and_says_so(stand_in):
    page = press(open_page(), "Run my buddy")
    page.text_area(key="request").input(f"  {agent.DEFAULT_REQUEST}\n").run()  # the same words
    press(page, "Run my buddy")

    assert len(stand_in.sessions) == 1  # no second model conversation
    assert not page.success  # a copy is never labeled as a live run
    assert [banner.value.startswith("**Cached copy** of your live run from") for banner in page.info] == [True]
    assert "no new model call was made" in page.info[0].value

    press(page, "Run again live")

    assert len(stand_in.sessions) == 2
    assert len(page.success) == 1 and not page.info


def test_a_changed_request_is_a_new_live_run_and_reaches_the_model(stand_in):
    page = press(open_page(), "Run my buddy")
    page.text_area(key="request").input("Is the multiply function correct?").run()
    press(page, "Run my buddy")

    assert len(stand_in.sessions) == 2
    assert "<visitor_request>\nIs the multiply function correct?\n</visitor_request>" in stand_in.sessions[1].texts()[0]
    assert len(page.success) == 1 and not page.info
    assert "Request: “Is the multiply function correct?”" in words(page)


def test_an_empty_request_falls_back_to_the_default_request(stand_in):
    page = open_page()
    page.text_area(key="request").input("   ").run()
    press(page, "Run my buddy")

    assert agent.DEFAULT_REQUEST in stand_in.sessions[0].texts()[0]


def test_choosing_another_program_removes_the_previous_result(stand_in):
    page = press(open_page(), "Run my buddy")
    assert "test_fractional_division" in words(page)

    page.selectbox(key="case_id").select("task_counter").run()
    said = words(page)

    assert page.session_state["view"] is None
    assert "Nothing has been investigated yet" in said
    for stale in ("Case report", "Activity trace", "test_fractional_division", "assert 3 == 3.5"):
        assert stale not in said


def test_a_second_program_gets_its_own_conversation_and_only_its_own_evidence(stand_in):
    page = press(open_page(), "Run my buddy")
    page.selectbox(key="case_id").select("task_counter").run()
    stand_in.script = task_counter_script
    press(page, "Run my buddy")
    said = words(page)

    first, second = stand_in.sessions
    assert "<selected_case>task_counter</selected_case>" in second.texts()[0]
    assert "calculator" not in json.dumps(second.sent)  # nothing from the first case was sent along
    assert "All 3 supplied tests passed." in said
    for stale in ("test_fractional_division", "assert 3 == 3.5", "sample_code/calculator.py", "1 of 7"):
        assert stale not in said


def test_reset_clears_the_result_the_cached_copies_and_the_inputs(stand_in):
    stand_in.script = task_counter_script
    page = open_page()
    page.selectbox(key="case_id").select("task_counter").run()
    page.text_area(key="request").input("Which test matters most?").run()
    press(page, "Run my buddy")
    assert page.session_state["cache"] and "Case report" in words(page)

    press(page, "Reset")
    said = words(page)

    assert page.selectbox(key="case_id").value == "calculator"
    assert page.text_area(key="request").value == agent.DEFAULT_REQUEST
    assert page.session_state["view"] is None and page.session_state["cache"] == {}
    assert "Nothing has been investigated yet" in said
    assert "Case report" not in said and "3 passed" not in said
    assert [toast.value.startswith("Reset done") for toast in page.toast] == [True]


def test_after_reset_the_same_request_is_investigated_again(stand_in):
    page = press(open_page(), "Run my buddy")
    press(page, "Reset")
    press(page, "Run my buddy")

    assert len(stand_in.sessions) == 2  # not the cached copy from before the reset
    assert len(page.success) == 1 and not page.info


def test_a_new_browser_session_starts_empty_and_shares_no_results(stand_in):
    press(open_page(), "Run my buddy")
    newcomer = open_page()

    assert newcomer.session_state["view"] is None and newcomer.session_state["cache"] == {}
    assert "Case report" not in words(newcomer)

    press(newcomer, "Run my buddy")

    assert len(stand_in.sessions) == 2  # not served from the first visitor's cache
    assert len(newcomer.success) == 1 and not newcomer.info


# --- When the model service is unavailable ---------------------------------------


def test_without_a_key_the_page_says_so_and_offers_the_labeled_replay():
    page = press(open_page(key=None), "Run my buddy")  # the real session; creating a client would fail the check
    said = words(page)

    assert titles(page.error) == ["Pip's AI model is not connected"]
    assert "no request was sent and nothing was investigated" in said
    assert "Visitors never need a key." in said
    assert not page.success and "Case report" not in said  # nothing here looks like a result
    assert "Model calls: 0 of 5 · Tool runs: 0 of 4" in said
    assert page.session_state["runs_started"] == 0  # a run that could not start is not counted

    press(page, "Open a saved replay instead")

    assert page.session_state["mode"] == app.REPLAY
    assert len(page.warning) == 2 and all("REPLAY of a saved run" in banner.value for banner in page.warning)
    assert not page.success or all("Live run" not in banner.value for banner in page.success)


def test_a_rejected_key_is_a_service_problem_and_the_key_is_never_shown(fake_service):
    fake_service.replies = [status_error(401, "authentication_error", f"invalid x-api-key: {FAKE_KEY}", anthropic.AuthenticationError)]
    page = press(open_page(), "Run my buddy")
    said = words(page)

    assert titles(page.error) == ["The AI service did not accept this app's key"]
    assert len(fake_service.requests) == 1  # a rejected key is not retried
    assert "sk-ant-" not in said
    assert app.plain("HTTP 401 · authentication_error · invalid x-api-key: [key hidden]") in said
    assert not page.success and "Case report" not in said
    assert "Open a saved replay instead" in [button.label for button in page.button]


def test_a_failure_in_the_middle_keeps_the_real_steps_and_draws_no_conclusion(fake_service):
    unreachable = anthropic.APIConnectionError(request=REQUEST)
    fake_service.replies = [tool_reply("inspect_case"), unreachable, unreachable]
    page = press(open_page(), "Run my buddy")
    said = words(page)

    assert titles(page.error) == ["The app could not reach the AI service"]
    assert len(fake_service.requests) == 3  # a connection problem is retried once, then the run stops
    assert '**Step 1 · Action:** `inspect_case("calculator")` :green-badge[ran]' in said
    assert "The steps below are real and happened before the run stopped." in said
    assert not page.success and "Case report" not in said
    assert "The most important finding" not in said and "tests failed" not in said
    assert page.session_state["cache"] == {}  # a stopped run is never kept as a cached answer


def test_a_service_that_cannot_be_reached_at_all_stops_the_run_and_explains_the_second_call(fake_service, monkeypatch):
    monkeypatch.setattr(agent, "RETRY_PAUSE_SECONDS", 0)  # the page's own test runner needs the real time.sleep
    unreachable = anthropic.APIConnectionError(request=REQUEST)
    fake_service.replies = [unreachable, unreachable]
    page = press(open_page(), "Run my buddy")
    said = words(page)

    assert titles(page.error) == ["The app could not reach the AI service"]
    assert "No action was taken in this run." in said
    assert "Model calls: 2 of 5 · Tool runs: 0 of 4" in said
    assert "The app tried once more, which used another model call." in said  # why two calls were used
    assert not page.success and "Case report" not in said
    assert "Open a saved replay instead" in [button.label for button in page.button]


@pytest.mark.parametrize("breaks", ["before the run starts", "during the run"])
def test_a_bug_in_the_app_is_reported_as_a_bug_in_the_app(monkeypatch, breaks):
    class BrokenSession:
        model = "broken"

        def __init__(self, api_key, model):
            if breaks == "before the run starts":
                raise RuntimeError(f"unexpected {FAKE_KEY}")

        def add_user_text(self, text):
            raise RuntimeError(f"unexpected {FAKE_KEY}")

    monkeypatch.setattr(model_client, "ClaudeSession", BrokenSession)
    page = press(open_page(), "Run my buddy")
    said = words(page)

    assert titles(page.error) == ["The app hit an unexpected error"]
    assert "not a finding about the classroom program" in said
    assert "sk-ant-" not in said
    assert app.plain("RuntimeError: unexpected [key hidden]") in said
    assert not page.success and "Case report" not in said
    assert not any(button.proto.disabled for button in page.button)  # the page is ready for another try


# --- Rationing live runs ---------------------------------------------------------


def test_a_browser_session_gets_a_limited_number_of_live_runs(stand_in):
    page = open_page()
    page.session_state["runs_started"] = app.RUNS_PER_SESSION
    press(page, "Run my buddy")
    said = words(page)

    assert titles(page.error) == ["Live runs are paused"]
    assert "Nothing was sent to the AI model and nothing was investigated." in said
    assert "Replay a saved run" in said
    assert stand_in.sessions == []
    assert not page.success and "Case report" not in said


def test_each_live_run_is_counted_and_a_cached_copy_is_not(stand_in):
    page = press(open_page(), "Run my buddy")
    press(page, "Run my buddy")  # the cached copy
    assert page.session_state["runs_started"] == 1

    press(page, "Run again live")
    assert page.session_state["runs_started"] == 2


def test_all_visitors_together_get_30_live_runs_an_hour_and_100_a_day():
    times, start = deque(), 1_000_000.0
    for hour in range(3):
        assert all(app.reserve_shared_run(times, start + hour * 3600 + second) for second in range(30))
        assert not app.reserve_shared_run(times, start + hour * 3600 + 30)  # the 31st run in one hour
    assert all(app.reserve_shared_run(times, start + 3 * 3600 + second) for second in range(10))
    assert not app.reserve_shared_run(times, start + 3 * 3600 + 10)  # the 101st run in one day
    assert len(times) == 100  # a refused run is not recorded
    assert app.reserve_shared_run(times, start + 86400)  # a day after the first run, its place is free again


# --- Replay ----------------------------------------------------------------------


def test_replay_is_labeled_top_and_bottom_and_starts_no_model_conversation(stand_in):
    page = open_page()
    page.button_group(key="mode").set_value(app.REPLAY).run()
    said = words(page)

    saved = app.load_saved_runs()
    first = next(iter(saved.values()))
    assert len(page.warning) == 2  # one label above the run and one below it
    for banner in page.warning:
        assert banner.value.startswith("**REPLAY of a saved run** · recorded") and "not a fresh run" in banner.value
        assert f"`{first['model']}`" in banner.value
    assert "Live run" not in said and "Cached copy" not in said
    assert "Activity trace" in said and "Case report" in said
    assert [option for option in page.selectbox(key="replay_choice").options] == [run["saved"]["title"] for run in saved.values()]
    assert "Run my buddy" not in [button.label for button in page.button]
    assert stand_in.sessions == []


def test_every_bundled_saved_run_is_a_complete_record_of_a_real_run():
    files = sorted(app.SAVED_RUNS.glob("*.json"))
    saved = app.load_saved_runs()

    assert files and sorted(saved) == [path.stem for path in files]  # every file loads
    for path in files:
        text = path.read_text(encoding="utf-8")
        record = json.loads(text)
        assert "sk-ant-" not in text
        assert record["model"].startswith("claude-")  # never the scripted stand-in
        assert "a real run against the live model" in record["saved"]["recorded_by"]
        assert record["saved"]["title"] and record["saved"]["note"]
        assert record["case_id"] in tools.CASES
        assert record["used"]["model_calls"] <= agent.MAX_MODEL_CALLS and record["used"]["tool_runs"] <= agent.MAX_TOOL_RUNS
        assert {"inspect_case", "run_checks"} <= {step["action"] for step in record["steps"] if step["status"] == "executed"}
        assert record["report"]["test_status"] == record["checks"]["status"]
        for line in record["report"]["evidence_lines"]:
            assert line in record["checks"]["output"]
        assert record["inspection"]["requirements"] == tools.CASES[record["case_id"]]["rules"]


def test_a_file_that_is_not_a_finished_run_is_left_out_of_the_replay_list(tmp_path, monkeypatch):
    finished = {"format": 1, "outcome": "report", "saved": {"title": "A finished run"}}
    (tmp_path / "1_finished.json").write_text(json.dumps(finished), encoding="utf-8")
    (tmp_path / "2_stopped.json").write_text(json.dumps({**finished, "outcome": "stopped"}), encoding="utf-8")
    (tmp_path / "3_untitled.json").write_text(json.dumps({**finished, "saved": {"title": ""}}), encoding="utf-8")
    (tmp_path / "4_broken.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "5_list.json").write_text("[1, 2]", encoding="utf-8")
    monkeypatch.setattr(app, "SAVED_RUNS", tmp_path)

    assert list(app.load_saved_runs()) == ["1_finished"]


# --- Showing other people's words safely -----------------------------------------


def test_text_from_the_model_or_a_visitor_is_shown_as_plain_text():
    assert app.plain("**bold** _x_ [link](http://example.com) <b>hi</b> # $5 a|b ~~no~~") == (
        r"\*\*bold\*\* \_x\_ \[link\](http\://example.com) \<b\>hi\</b\> \# \$5 a\|b \~\~no\~\~"
    )
    assert app.plain("line one\n\n# line two") == r"line one \# line two"  # one paragraph, no heading
    assert app.plain(":red-badge[Backed by a failing test]") == r"\:red-badge\[Backed by a failing test\]"


def test_code_in_backticks_is_kept_as_code():
    assert app.plain("Change `return a // b` to `return a / b`.") == "Change `return a // b` to `return a / b`."
    assert app.plain("`a * b` gives a*b") == r"`a * b` gives a\*b"
    assert app.plain("a lone ` stays plain") == r"a lone \` stays plain"
