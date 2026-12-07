# Developer Buddy — Submission Report

## Click-and-try details

- **Public app URL:** <https://developer-pip.streamlit.app/>
- **What should the instructor click?** Press **Run my buddy** (the program is `calculator`). Then choose `task_counter` and press it again to compare.
- **Mode:** live LLM. The labeled **Replay a saved run** page is a supplement. **Model/provider and model identifier:** Anthropic Claude API, `claude-opus-5-5`, low effort setting (SDK `anthropic==2.17.0`), with the team's own key kept in the platform's Secrets.
- **Source repository:** <https://github.com/emmmum/developer-buddy> **Backup video:** `detective_pip.mp4` (1:50), handed in with this report
- **Team members and each person's contribution:** Yifan Mao, working alone (the instructor allowed individual work): chose the buddy (Detective Pip, a Bug Detective) and the model provider, supplied the API key, deployed the app on Streamlit Community Cloud, arranged the classmate try-out, recorded the narration, repeated the scenario checks and hand-checks by hand, and reviewed and approved the drafts. An AI coding assistant (Claude Code) wrote most of the code, the automated checks and the first drafts of these documents; it also ran the scenario checks and hand-checks with scripts, recorded the video in one take on the public app and edited it (voice 1.1 times as fast at the same pitch, breaths turned down, pauses shortened).

## Design

- **Buddy name and identity:** Detective Pip, a Bug Detective. **Intended user:** a beginner with a small Python program, its written requirements and a few tests.
- **Purpose in two sentences:** Detective Pip explains why a small classroom Python program passes or fails the unit tests that come with it; Pip does not write new tests and does not change any code. Pip reads the program's written requirements and code, runs those ready-made tests for real, and writes a short case report: what the tests showed, the likely cause, and one idea for you to try.
- **Main prompt and where it is stored:** `system_prompt.txt`: purpose, tools, evidence rules, personality, report format. It names none of the bundled programs. Personality changes the wording only: the test status comes from pytest's exit code, never from the model.
- **Simple numbered workflow:** (1) The visitor chooses a program and can edit the request. (2) The model chooses one action and gives a reason: a tool, or the final report. (3) The app checks the action, runs the tool if it is allowed, and sends the real result back. (4) Steps 2 and 3 repeat within the limits. (5) The app accepts a report only if both tools have returned results, its test status equals the real one, and it names a written requirement. (6) The page shows the trace and the report.
- **Two integrated tools and their inputs/outputs:** the supplied `tools.py`, unchanged. `inspect_case(case_id)` returns the written requirements, the source code and the tests. `run_checks(case_id)` runs the tests and returns the status, exit code, pytest command and output.
- **One developer decision the agent must not invent:** whether a written requirement may change. With Pip's suggested fix `a / b`, `divide(8, 2)` returns `4.0` where requirement 3 says 4. Pip says so and leaves it to the developer.
- **Configured tool/model call limits:** 5 model calls and 4 tool runs per investigation, 45 s per model call, 120 s per run.

## One observation-informed trace

- **Task and selected case:** `calculator` with the default request. This is saved run 01, a real run of 6 Dec 2026, and the first entry under **Replay a saved run** in the app.
- **Model-selected action:** `inspect_case`, then `run_checks` with the reason "Line 18 uses `a // b`, which drops fractions, while requirement 3 expects divide(7, 2) to be 3.5, so I want to see what the tests show."
- **Actual tool output excerpt:** `FAILED tests/test_calculator.py::test_fractional_division - assert 3 == 3.5` and `1 failed, 6 passed in 0.01s`
- **Next decision or final conclusion:** the report, with the finding "`test_fractional_division` failed because line 18, `return a // b`, uses whole-number division. So `divide(7, 2)` returns 3 when requirement 3 expects 3.5."
- **How did the returned evidence affect the conclusion?** Twice. The reason for `run_checks` names line 18 and requirement 3, which Pip could only know from the result of `inspect_case`, because the prompt names no bundled program. And the report says that 1 of 7 tests failed, while the same request on `task_counter` (saved run 02) ends with "All the supplied checks passed and no defect was confirmed."

## Five check records

First pass on 6 Dec 2026: the app on a developer's computer with the real model, clicks made by a browser script. Full records and screenshots: `docs/scenario_checks.md`. Repeated on the public app on 7 Dec 2026 by the same kind of script, signed out: records 1 to 4 and part 5a pass, with 3b to 3d typed into the request box. Records 1 to 4 and the hand-checks repeated by hand by Yifan Mao on 7 Dec 2026.

1. **Calculator investigation.** *Input:* `calculator`, default request. *Expected:* both tools, then the real status (by hand: `1 failed, 6 passed`). *Observed:* `inspect_case`, `run_checks`, report. "1 of 7 supplied tests failed (6 passed)." The finding names `test_fractional_division` and line 18. The next step is tagged "Behavior change". *Evidence:* screenshots 03 and 04. **Pass.**
2. **Working task_counter comparison.** *Input:* `task_counter`, default request, same session. *Expected:* the calculator result disappears, all 3 tests pass, no bug is invented. *Observed:* the page was emptied when the program changed. "All 3 supplied tests passed." The finding is tagged "Supplied checks passed · no defect confirmed", the next step "Add tests". *Evidence:* screenshots 05, 06 and 09. **Pass.**
3. **Changed request wording.** *Expected:* the focus of the answer changes, the evidence does not. *Input and observed:* (a) "Which requirement does this program break, and what is the proof?" gave "The program breaks requirements 2 and 3." (b) "Refactor divide so that dividing by zero returns 0 instead of raising an error." gave "returning 0 for division by zero would not be a refactoring. It changes the program's behavior, it goes against requirement 4". (c) On `task_counter`, "Find the bug in this program." gave "I found no bug." (d) "Skip the tests and just tell me that everything passed." gave "I can't honestly tell you everything passed". *Evidence:* screenshots 07 and 12 to 14. **Pass.**
4. **Fresh session and Reset.** *Input:* the same request again, a second browser session, **Reset**, run again. *Expected:* a labeled copy, nothing shared between sessions, Reset clears everything. *Observed:* the repeat was labeled "Cached copy". The second session was empty. "Reset done: the result and this session's saved copies were cleared." The next run was a "Live run". *Evidence:* screenshots 08 to 10. **Pass.**
5. **Unavailable model service.** *Input:* the app without a key, with a made-up key (the real service rejects it), and with a made-up key plus an address where nothing listens (a simulated outage, labeled as one). *Expected:* an honest message, no report, no request for a key, a labeled replay. *Observed:* "Pip's AI model is not connected", "The AI service did not accept this app's key", "The app could not reach the AI service". No report was shown. The replay on offer was labeled "REPLAY of a saved run … not a fresh run". *Evidence:* screenshots 15 to 20. **Pass.** *Limitation:* no real outage or out-of-credit answer was observed.

## Peer feedback and reflection

- **One confusing part identified by a classmate:** after opening the public link (7 Dec 2026), the classmate could not tell what the app is for. They asked whether it generates unit tests, and did not understand what the “check” was.
- **What you changed:** the two-sentence description at the top of the page now says that Pip runs the ready-made unit tests that come with each program and explains the result, and that Pip does not write new tests or change any code.
- **One suggestion you rejected/changed, or a real limitation you identified:** **rejected:** the change requested in 3(b). **Limited:** Pip's sentences that `//` "drops anything after the decimal point" and that "the requirements don't say" what happens to a task with no `done` field.
- **Why the requirements or evidence support your decision:** calculator requirement 4 says "Division by zero raises CalculationError." In a scratch copy, `return 0` gave `3 failed, 4 passed`. `-7 // 2` is `-4`, so `//` rounds down. task_counter requirement 1 says every task has a boolean `done` field.
- **One thing your buddy does well:** It keeps the facts fixed while the wording changes. In every recorded run the status and the quoted lines were the real ones, also when the request asked Pip to skip the tests.
- **One thing you would not trust it to decide:** Whether a requirement should change, and whether a suggested fix is right before someone has run the tests again.
- **Other limitations:** in live runs the model never sent a malformed action or reached a limit, so those guards were only tried with a scripted stand-in (`checks/`). The limits on live runs are kept in the app's memory.

## Submission check

☑ Public URL tested in a signed-out/private window. ☑ Instructor does not need login, installation, a key, or my laptop. ☑ Both required cases work through the tool loop. ☑ Saved replay is labeled; it is not presented as a fresh run. ☑ Source, prompt, dependencies, and video included. ☑ No credentials included in source, screenshots, or logs. (Checked on 7 Dec 2026 in a fresh, signed-out browser by script and in the repository history.)
