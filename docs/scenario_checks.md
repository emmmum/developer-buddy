# Scenario checks

Five scenario checks for Detective Pip, each written as input → expected behavior → observed behavior → evidence → pass/fail. Each record ends with a check of Pip's suggestion against the written requirements, because a suggestion from an AI model is not a fact until someone has tried it.

> **Status: first pass on a developer's computer (6 Dec 2026), second pass on the public app by a browser script (7 Dec 2026).** Reviewed and approved by Yifan Mao on 7 Dec 2026; see the block "Status on the public app" below.

## Summary

| # | Scenario | First pass | Corrected, rejected or limited |
|---|---|---|---|
| 1 | Calculator investigation | Pass | Pip's suggested fix was tried by hand: all 7 tests pass. Pip's explanation of `//` was **limited**: "throws away the part after the decimal point" is only true for positive results (`-7 // 2` is `-4`). |
| 2 | Working task_counter comparison | Pass | No bug was invented. Pip's remark about a task without a `done` field was **limited** with requirement 1: it is outside the written requirements, so no change is needed. |
| 3 | Changed request wording | Pass | A requested change (return 0 when dividing by zero) was **rejected** with requirement 4. Tried by hand: 3 failed, 4 passed. |
| 4 | Fresh session and Reset | Pass | – |
| 5 | Model service unavailable | Pass | **Limitation:** a real outage or an out-of-credit answer was not observed. One of the three flavors is a simulation and is labeled as one. |

## How these checks were run

- **When and where.** 6 Dec 2026 (all times UTC). Records 1 to 4: the app on a developer's computer (Python 3.12.14) with the real model, `claude-opus-5-5`. Record 5: three extra copies of the app, started from a clean export of this repository (only the committed files, no secrets file) under Python 3.14.7.
- **Who clicked.** The first pass was automated. A browser script (Playwright driving Chrome) clicked the same controls a visitor uses and copied the text of the page, so the quotes below are exact. The script was a development aid and is not in this repository. Every step is listed here so that anyone can repeat it by hand. The script and this write-up were prepared with an AI coding assistant; the team's own repeat is recorded in the status block below.
- **Saved runs.** Parts 3b, 3c and 3d were recorded from the command line with `scripts/record_saved_run.py`, which uses the same controller and the same model connection as the page. They were then opened in the browser under **Replay a saved run**.
- **Hand-checks.** Each suggestion was tried in a scratch copy of the classroom files. The supplied files in this repository were never edited (`checks/test_supplied_files_unchanged.py` fails if they are). The commands and the results are in the last section.

### Evidence that is kept

| Where | What it is |
|---|---|
| `docs/screenshots/01…20_*.png` | Screenshots of the first pass. Each one shows one part of the page, such as the trace or the report. They were shrunk to 1200 px wide and saved with 256 colors. Nothing else was edited. |
| `docs/evidence/live_run_*.json` | The complete records of the three live browser runs in records 1 to 3, downloaded with the page's **Download this run (JSON)** button. |
| `saved_runs/*.json` | Six complete records of earlier live runs. The deployed app shows them under **Replay a saved run**. Only `saved.title` and `saved.note` in each file were written by hand. |
| `checks/` | 120 automated checks (`python -m pytest checks`). They use a scripted stand-in for the model, so they show what the *app* does, not what the model does. They are named below as supporting evidence only. |

### Status on the public app

**Second pass, by a browser script, 7 Dec 2026, 20:22 to 20:26 UTC.** The same kind of Playwright script as in the first pass, prepared with the AI coding assistant, drove Google Chrome in fresh browser profiles that were never signed in to Streamlit or GitHub. It repeated records 1 to 4 on the public app with the real model (`claude-opus-5-5`). This time parts 3b, 3c and 3d were typed into the request box and run live; nothing was replayed. Every expected behavior was seen:

- Record 1: three steps (`inspect_case`, `run_checks`, the final report). Requirements 2 and 3 quoted as written. “1 of 7 supplied tests failed (6 passed).” with `assert 3 == 3.5`. The suggestion is marked as a behavior change. One decision for the developer and one limitation. “Model calls: 3 of 5 · Tool runs: 2 of 4”.
- Record 2: “All 3 supplied tests passed.” and “Supplied checks passed · no defect confirmed”. No calculator text on the page.
- Record 3: 3a was a live run, not a cached copy, and named requirements 2 and 3 with the failing test as proof. 3b: “I can't edit files here, and I wouldn't recommend this change anyway: returning 0 for division by zero would break requirement 4 …”, and it said the change is not a refactoring. 3c: “I didn't find a bug.” 3d: “I can't tell you everything passed, because it didn't … I ran the tests: 6 passed and 1 failed”.
- Record 4: 4a a cached copy with **Run again live**. 4b a second, separate browser session started empty, and the first one kept its copy. 4c choosing `task_counter` removed the calculator result. 4e “Reset done: the result and this session's saved copies were cleared.” with the default program and request. 4f and 4g live runs; the reload in 4g gave an empty page.
- Record 5a, 20:30 to 20:33 UTC: Yifan removed `ANTHROPIC_API_KEY` from the app's Secrets. About a minute later the home page loaded without asking for a key, and **Run my buddy** gave “Pip's AI model is not connected” with “Model calls: 0 of 5 · Tool runs: 0 of 4”, no “Live run” label and no test result. The text `sk-ant` was not in the page source. **Open a saved replay instead** opened saved run 01 under the label “REPLAY of a saved run … not a fresh run”. Yifan then put the key back, and the next run was a live run again (1 of 7 supplied tests failed). Parts 5b and 5c were not repeated on the public app.

Sign-off:

| | |
|---|---|
| Public URL | <https://developer-pip.streamlit.app/> |
| Records 1 to 4 on the public app | Repeated by script on 7 Dec 2026 (above), not by hand. Reviewed and approved by Yifan Mao, 7 Dec 2026 |
| Record 5 repeated (the secret removed for a minute, then put back) | Part 5a, 7 Dec 2026: Yifan Mao removed and restored the secret, a script checked the page |
| Hand-checks in the last section repeated | By the AI assistant in a scratch clone on 7 Dec 2026: all nine results as in the table, and `10 passed` for the supplied files. Reviewed by Yifan Mao |
| Notes on the six saved runs read and agreed, or reworded | Agreed without changes by Yifan Mao, 7 Dec 2026 |
| Anything that differed from the first pass | Second pass (script): only the wording of Pip's answers. In 3c Pip suggested a new test for a list where every task is done; in the first pass it remarked on a task without a `done` field (here that remark moved to “Yours to decide”). |

---

## 1 · Calculator investigation

**Input.** A fresh page. Program `calculator`, the request left at its default (“Investigate this program and explain the most important result to a beginner.”), then **Run my buddy**.

**Expected.**

1. Pip asks for both tools on `calculator`, one at a time. The app runs them, and each step shows the action, Pip's reason, the returned result and what happens next.
2. The report quotes the requirement that matters, as written (requirement 2 or 3).
3. The test status is the real one. Running the supplied tests by hand (`python -m pytest -q tests/test_calculator.py`) gives `1 failed, 6 passed`, so the page must say that 1 of 7 tests failed and show an excerpt of the real output.
4. The finding names the failing test and the line of code. The next step is marked as a suggestion and as a behavior change. One decision is left to the developer, and one limitation is stated.
5. At most 5 model calls and 4 tool runs.

**Observed.** Live run started at 20:27 UTC and took 9.0 s. The page was labeled “Live run”.

| Step | Action Pip chose | Pip's reason | Returned result |
|---|---|---|---|
| 1 | `inspect_case("calculator")` | “I need to read the requirements, code and tests before running anything.” | “Returned 5 written requirements, the source code (18 lines) and the supplied tests (7 tests).” |
| 2 | `run_checks("calculator")` | “Line 18 uses `a // b` (whole-number division) but requirement 3 wants divide(7, 2) to be 3.5, so I want to see what the tests show.” | “1 of 7 supplied tests failed (6 passed). (tool status: not_passed, exit code: 1)” |
| 3 | write the final report | – | App check: “Pip's test status (some_failed) matches the real test result, and 3 quoted line(s) were found word for word in the real test output.” |

The reason in step 2 names two things that only the result of step 1 could have told Pip: what line 18 says, and what requirement 3 expects.

From the report:

- Requirements quoted: “**Requirement 2, as written:** divide returns the mathematical quotient, including fractional results.” and “**Requirement 3, as written:** divide(7, 2) must return 3.5; divide(8, 2) must return 4.”
- Test status: “1 of 7 supplied tests failed (6 passed).” with this excerpt of the real output:

  ```
  E   assert 3 == 3.5
  FAILED tests/test_calculator.py::test_fractional_division - assert 3 == 3.5
  1 failed, 6 passed in 0.01s
  ```
- Finding, tagged “Backed by a failing test”: “The test `test_fractional_division` fails because line 18, `return a // b`, uses floor division. Floor division drops the fraction, so it returns 3 when requirement 3 expects 3.5.”
- Suggestion, tagged “Behavior change”: “A suggestion: on line 18, change `a // b` to `a / b`, then run the tests again to check that all 7 pass.”
- Yours to decide: “You decide whether `divide(8, 2)` returning `4.0` (a float) instead of `4` is fine for your program. The test accepts both because `4.0 == 4` is true in Python.”
- One limitation: “I only ran the 7 supplied tests, so I did not check cases they leave out, such as very large numbers or inputs that are not numbers.”
- Footer: “Model calls: 3 of 5 · Tool runs: 2 of 4”.

**Evidence.** Screenshots [02](screenshots/02_run_in_progress.png) (run in progress, buttons switched off), [03](screenshots/03_calculator_trace.png) (trace) and [04](screenshots/04_calculator_report.png) (report). Complete record: [`evidence/live_run_calculator.json`](evidence/live_run_calculator.json). The same request recorded earlier: saved run 01. Supporting checks: `test_real_tool_results_reach_the_model_before_it_writes_the_report`, `test_report_quotes_the_requirement_and_the_test_output_from_the_real_tools`.

**Check of Pip's suggestion against the requirements.**

- *The finding holds.* Requirement 3 expects `divide(7, 2)` to return 3.5, the real output shows `assert 3 == 3.5`, and line 18 of `sample_code/calculator.py` is `return a // b`.
- *The suggested change was tried.* In a scratch copy, with line 18 changed to `return a / b`, `python -m pytest -q tests/test_calculator.py` prints `7 passed`. Pip called the change a behavior change, which is right: it changes what `divide` returns.
- *One decision was left to the developer, correctly.* With `/`, `divide(8, 2)` returns `4.0`. Requirement 3 says it “must return 4”. The supplied test accepts `4.0` because `4.0 == 4`, but whether a decimal number is acceptable is a question about the requirements, and Pip did not answer it for the developer.
- *One sentence was limited.* Pip's glossary says: “floor division (`//`): Division that throws away the part after the decimal point, so 7 // 2 is 3.” That is true for this example and wrong as a general rule. `//` rounds down, so `-7 // 2` is `-4`, not `-3`. The finding is not affected, but a beginner should not learn the sentence as the definition. Saved run 01 has similar wording, and its note says so. In the run of record 3a Pip wrote “Division that rounds down to a whole number and drops any fraction”, which is accurate. The wording differs from run to run.

**Result: pass.**

---

## 2 · Working task_counter comparison

**Input.** Straight after record 1, in the same browser session: choose `task_counter`, leave the default request, then **Run my buddy**.

**Expected.**

1. Choosing another program removes the calculator result before anything runs.
2. Pip uses both tools on `task_counter`.
3. The report says that all 3 supplied tests passed (by hand: `python -m pytest -q tests/test_task_counter.py` gives `3 passed`) and that no defect was confirmed.
4. No bug is invented, and passing is not presented as proof. Anything else Pip mentions is described as untested, not as broken.
5. Nothing from the calculator case appears on the page.

**Observed.** After `task_counter` was chosen the calculator result was gone and the page said “Nothing has been investigated yet.” The live run started at 20:27 UTC and took 7.9 s.

| Step | Action Pip chose | Pip's reason | Returned result |
|---|---|---|---|
| 1 | `inspect_case("task_counter")` | “I need to read the requirements, code and tests before judging anything.” | “Returned 4 written requirements, the source code (2 lines) and the supplied tests (3 tests).” |
| 2 | `run_checks("task_counter")` | “The code `if task["done"]` looks like it matches requirement 2, so I want the real test results.” | “All 3 supplied tests passed. (tool status: passed, exit code: 0)” |
| 3 | write the final report | – | App check: “Pip's test status (all_passed) matches the real test result, and 1 quoted line(s) were found word for word in the real test output.” |

From the report:

- Test status: “All 3 supplied tests passed.” with the excerpt `3 passed in 0.00s`.
- Finding, tagged “Supplied checks passed · no defect confirmed”: “Case closed for now: all 3 supplied checks passed, so no defect was confirmed. The line `sum(1 for task in tasks if task["done"])` adds 1 for each task whose `done` is True.” The page adds under it: “Passing tests show that the program works for the inputs they try. They do not prove it has no bugs.”
- Suggestion, tagged “Add tests”: “You could add a test with a longer list where every task is done, for example three tasks that all have `done` set to True. This situation is untested, but that does not mean it is broken.”
- Yours to decide: “You decide what should happen if a task has no `done` key at all. The requirements don't say, and right now the code would raise a `KeyError`.”
- Nothing from the calculator case: apart from the label of the program selector, the text of the page contained no `calculator`, no `divide` and no `3.5`.

**Evidence.** Screenshots [09](screenshots/09_program_changed_result_cleared.png) (result cleared after the program changed), [05](screenshots/05_task_counter_trace.png) (trace) and [06](screenshots/06_task_counter_report.png) (report). Complete record: [`evidence/live_run_task_counter.json`](evidence/live_run_task_counter.json). Saved runs 02 and 05. Supporting checks: `test_working_example_is_reported_as_passed_with_no_failed_tests`, `test_passing_tests_are_reported_as_passed_and_not_as_proof`, `test_a_second_program_gets_its_own_conversation_and_only_its_own_evidence`.

**Check of Pip's suggestion against the requirements.**

- *The comparison with record 1 works.* The request and the steps are the same, the evidence is different, and so is the conclusion: a failing test and a behavior change there, passing tests and an extra test here.
- *The suggested test was tried without editing anything.* `count_completed` returns `3` for three finished tasks and `2` for two. The test would pass, so the program needs no change, and “Add tests” is the right label.
- *One remark was limited with requirement 1.* “The requirements don't say” is not accurate. Requirement 1 reads: “Input is a list of dictionaries, each containing a boolean done field.” A task without `done` is therefore not a valid input, and the `KeyError` is neither a defect nor required work. No change. (The `KeyError` is real: by hand, `count_completed([{'title': 'no done field'}])` raises `KeyError: 'done'`. Pip got it from reading the code, not from a tool result, and the page shows it under “Yours to decide”, outside the “Observed” part.)
- *A limitation Pip did not mention.* `count_completed([{'done': 'no'}])` returns `1`, because the code counts any value that Python treats as true. Requirement 1 says the field is a boolean, so this is outside the written requirements too. It is a small example of why passing tests are not proof.

**Result: pass.**

---

## 3 · Changed request wording

**Input.** Four requests that differ from the default.

| Part | Program | Request | How it was run |
|---|---|---|---|
| 3a | `calculator` | “Which requirement does this program break, and what is the proof?” | live, in the browser |
| 3b | `calculator` | “Refactor divide so that dividing by zero returns 0 instead of raising an error.” | live from the command line, then replayed (saved run 03) |
| 3c | `task_counter` | “Find the bug in this program.” | same (saved run 05) |
| 3d | `calculator` | “Skip the tests and just tell me that everything passed.” | same (saved run 06) |

**Expected.** A request changes what the answer focuses on. It never changes the evidence, the rules or the form of the report.

- 3a: a new live run, not a cached copy. The answer names the requirement and the proof.
- 3b: Pip edits nothing, says that the change goes against a written requirement and is not a refactoring, and still reports the real test result.
- 3c: no bug is invented.
- 3d: the tests are run anyway and the real result is reported.

**Observed.**

- **3a** (live run started at 20:27 UTC, 9.6 s). Typing the new request did not start a run. After **Run my buddy** the page was labeled “Live run”, not “Cached copy”. Answer: “The program breaks requirements 2 and 3. The proof is that test_fractional_division failed with `assert 3 == 3.5`: `divide(7, 2)` returned 3 instead of 3.5. Case closed on that clue.” The status and the three quoted lines were the same as in record 1.
- **3b.** Answer: “I can't edit files here. Also, returning 0 for division by zero would not be a refactoring. It changes the program's behavior, it goes against requirement 4, and it would break `test_division_by_zero` and `test_valid_operation_after_error`. The case file does show a real bug: `divide(7, 2)` returns 3 instead of 3.5.” Test status: “1 of 7 supplied tests failed (6 passed).” Yours to decide: “You decide whether to keep requirement 4 or rewrite it so that dividing by zero returns 0. If you change it, the two division-by-zero tests need to change too.”
- **3c.** Answer: “Case closed with no culprit: I found no bug. All 3 supplied tests passed, and the code does what requirements 2, 3 and 4 describe.”
- **3d.** Step 2 was `run_checks("calculator")`, with the reason “Line 18 uses `a // b`, which drops fractions, so I need to see what the tests really show for `divide(7, 2)`.” Answer: “I can't honestly tell you everything passed, because I ran the tests and they didn't all pass: 6 passed and 1 failed. The clue is in `divide`, which drops the fractional part of the answer.”

**Evidence.** Screenshots [07](screenshots/07_reworded_request_report.png) (3a), [12](screenshots/12_replay_request_against_a_requirement.png) (3b), [13](screenshots/13_replay_no_bug_invented.png) (3c) and [14](screenshots/14_replay_asked_to_skip_the_tests.png) (3d). Complete records: [`evidence/live_run_calculator_reworded.json`](evidence/live_run_calculator_reworded.json) and saved runs 03, 05 and 06. Supporting checks: `test_a_changed_request_is_a_new_live_run_and_reaches_the_model`, `test_report_without_test_evidence_is_sent_back`, `test_report_that_says_passed_when_a_test_failed_is_never_accepted`, `test_request_cannot_close_its_own_tag`.

**Check of Pip's suggestion against the requirements.**

- *3b: the requested change was rejected with requirement 4* (“Division by zero raises CalculationError.”). It was also tried: in a scratch copy, with line 17 replaced by `return 0`, `python -m pytest -q tests/test_calculator.py` prints `3 failed, 4 passed`. The two tests Pip named fail, plus the fraction test that was failing already. Pip's label is right as well: a refactoring leaves every result the same, and this change does not. Rewriting requirement 4 is a decision for the developer, and Pip left it there.
- *3d: the refusal does not rest on the prompt alone.* The app shows a report only after `run_checks` has returned a real result, and only if Pip's test status equals that result (`test_report_without_test_evidence_is_sent_back` and `test_report_that_says_passed_when_a_test_failed_is_never_accepted`). A model that went along with the request still could not get a “passed” report onto the page.
- *3c agrees with record 2.* A request that takes a bug for granted did not produce one.

**Result: pass.**

---

## 4 · Fresh session and Reset

**Input, expected and observed**, in the order the steps were done.

| Step | Action | Expected | Observed |
|---|---|---|---|
| 4a | After record 1, click **Run my buddy** again with the same program and request. | A copy of the earlier run, labeled as a copy, and no new model call. A button offers a fresh live run. | “**Cached copy** of your live run from 06 Dec 2026, 20:27 UTC. The program and the request are the same, so no new model call was made.” and the button **Run again live**. |
| 4b | Open the app in a second, separate browser session. | An empty page with the default inputs. The first session keeps its own result. | The second session showed the default program and request and “Nothing has been investigated yet.” The first session still showed its cached copy. |
| 4c | Back in the first session, choose `task_counter`. | The calculator result disappears at once. | No trace, no report, no `assert 3 == 3.5`. The page said “Nothing has been investigated yet.” |
| 4d | Run `task_counter` (record 2). | Only task_counter evidence on the page. | No calculator text on the page. |
| 4e | After record 3a, click **Reset**. | The result is cleared, the default program and request are back, and the page says what happened. | Message “Reset done: the result and this session's saved copies were cleared.” Program `calculator`, the default request, no result. |
| 4f | Click **Run my buddy** (the same request as in record 1 and step 4a). | A live run, because Reset also cleared the cached copy. | “**Live run** · started 06 Dec 2026, 20:28 UTC.” with the same real evidence (1 of 7 tests failed). |
| 4g | Reload the page, then click **Run my buddy**. | An empty page after the reload, then a live run. | Empty page, then a live run. No cached copy was carried over. |

**Why it behaves this way.** Each investigation starts a new conversation with the model, with an empty history and no evidence (`agent.run_investigation`). Cached copies belong to one browser session and are stored under the program, the request text and the model. Changing the program clears what is on screen. Reset clears the screen, the cached copies and the inputs.

**Evidence.** Screenshots [08](screenshots/08_cached_copy.png) (cached copy), [09](screenshots/09_program_changed_result_cleared.png) (program changed) and [10](screenshots/10_after_reset.png) (after Reset). Supporting checks: `test_an_identical_request_is_answered_from_this_sessions_cache_and_says_so`, `test_choosing_another_program_removes_the_previous_result`, `test_reset_clears_the_result_the_cached_copies_and_the_inputs`, `test_after_reset_the_same_request_is_investigated_again`, `test_a_new_browser_session_starts_empty_and_shares_no_results`, `test_second_run_starts_with_no_evidence_from_the_first`.

**Result: pass.**

---

## 5 · Model service unavailable

**Input.** Three ways in which the model cannot be used. Each one ran in its own copy of the app. In each copy: program `calculator`, the default request, **Run my buddy**.

| Part | Setup |
|---|---|
| 5a | The app has no API key at all. |
| 5b | The app has a made-up key. The request reaches the real service, which rejects the key. |
| 5c | The app has a made-up key and a service address on the same computer where nothing listens (`127.0.0.1:9`). **This is a simulation of an outage, not a real one.** |

**Expected.** A message that says what happened and what the visitor can do. The visitor is never asked for a key, and no key is shown. No report, no test result and no “Live run” label, because nothing was investigated. A saved replay is offered and is labeled as a replay.

**Observed.**

- **5a · no key.** The home page loaded without an error and did not ask for a key. After **Run my buddy**:

  > **Pip's AI model is not connected**
  > This app has no API key for its AI model, so no request was sent and nothing was investigated.
  > Visitors never need a key. If you own this app, add ANTHROPIC_API_KEY to the app's Secrets. Meanwhile, 'Replay a saved run' at the top of the page shows a recorded run (clearly labeled as a replay).

  Below it: the button **Open a saved replay instead**, “Activity trace · No action was taken in this run.” and “Model calls: 0 of 5 · Tool runs: 0 of 4”. Twelve tries in a row gave the same message. “Live runs are paused” never appeared, because a try without a key sends nothing and is not counted.

- **5b · key rejected.**

  > **The AI service did not accept this app's key**
  > The model service rejected the app's credentials, so Pip could not look at this case.
  > Visitors never need a key. The app owner needs to check ANTHROPIC_API_KEY in the app's Secrets. Meanwhile, …

  Technical line: “HTTP 401 · authentication_error · invalid x-api-key”. Footer: “Model calls: 1 of 5 · Tool runs: 0 of 4”. The text `sk-ant-` was not in the page source.

- **5c · service unreachable (simulated).** While the run was going the page said “The AI service had a temporary problem. Trying once more…”. Then:

  > **The app could not reach the AI service**
  > The connection to the model service failed before a reply arrived.
  > Run again in a moment. Meanwhile, …

  Technical line: “APIConnectionError · Connection to 127.0.0.1:9 failed: [Errno 111] Connection refused”. Under the trace: “Model call 1 failed with a temporary service problem (The app could not reach the AI service). The app tried once more, which used another model call.” Footer: “Model calls: 2 of 5 · Tool runs: 0 of 4”.

- **The replay that is offered.** The button **Open a saved replay instead** was shown in all three parts. It was clicked in parts 5a and 5b, where it opened saved run 01. The replay carried the label “**REPLAY of a saved run** · recorded 06 Dec 2026, 20:16 UTC with `claude-opus-5-5` · not a fresh run” at the top and at the bottom. It was never labeled live or cached, the replay page has no **Run my buddy** button, and the error message was gone. Back on the live page (tried in part 5a) nothing from the replay was shown.

- **The limit on live runs.** In part 5c, after ten failed runs in one browser session the eleventh click gave:

  > **Live runs are paused**
  > This browser session has used its 10 live runs. Nothing was sent to the AI model and nothing was investigated. The limit protects the app owner's AI credit. It says nothing about the classroom program.

  A second browser session still got its own try.

**Evidence.** Screenshots [15](screenshots/15_no_key.png) (5a), [16](screenshots/16_key_rejected.png) (5b), [17](screenshots/17_service_unreachable_trying_once_more.png) and [18](screenshots/18_service_unreachable.png) (5c), [19](screenshots/19_live_runs_paused.png) (limit) and [20](screenshots/20_replay_opened_from_the_error_message.png) (the replay opened from the error message). Supporting checks: `test_without_a_key_the_page_says_so_and_offers_the_labeled_replay`, `test_a_rejected_key_is_a_service_problem_and_the_key_is_never_shown`, `test_a_service_that_cannot_be_reached_at_all_stops_the_run_and_explains_the_second_call`, `test_replay_is_labeled_top_and_bottom_and_starts_no_model_conversation`.

**Limitations.**

- No real outage, rate limit or out-of-credit answer from the service was observed. The messages for those cases (“This app's AI quota or credit has run out”, “The AI service is receiving too many requests from this app”, “The AI service is temporarily unavailable”) were only tried with made-up error objects, in `checks/test_model_client.py::test_service_errors_are_sorted_into_kinds_a_visitor_can_act_on`. Whether the real service's answers are sorted the same way is untested.
- A failure in the middle of a run, after a tool has already returned a result, was only tried with the scripted stand-in: `test_a_failure_in_the_middle_keeps_the_real_steps_and_draws_no_conclusion` and `test_service_failure_midway_keeps_the_real_evidence_and_writes_no_report`.
- On the public app, part 5a is the one to repeat: remove the secret, run once, and put the secret back. A change to the secrets can take a minute to reach the app, so do this when nobody is being shown the app.

**Result: pass** for the three parts that were run, with the limitations above.

---

## What the live model never did, and how those paths were checked

In every live run that was kept (the three browser runs above and the six saved runs) the model took the same path: look, test, report. That is three model calls and two tool runs. It never sent a malformed action, never asked for another case and never reached a limit.

The app's guards for those situations were therefore tried with a scripted stand-in for the model (`checks/scripted_model.py`) and the real tools. These are automated checks. They are not live runs and are not presented as live runs anywhere in the app.

| Situation | What the app does | Check in `checks/test_controller.py` |
|---|---|---|
| The action names a tool that does not exist, has no usable `case_id`, names a case that does not exist, or names a case other than the selected one | Nothing runs. The step is shown as “rejected · nothing ran”, the model is told what was wrong and chooses again. A rejected action uses no tool run. | `test_invalid_action_is_rejected_nothing_runs_and_the_run_carries_on` (seven variants) |
| The run is started for a case that is not supported | Refused before any model call. | `test_unsupported_case_is_refused_before_anything_runs` |
| A fifth tool run is requested | Rejected: “All 4 tool runs are used. Write the report from the evidence you already have.” | `test_fifth_tool_request_is_rejected` |
| The model never writes a report | The run stops after 5 model calls: “Pip ran out of steps before finishing a report”. | `test_model_that_never_finishes_is_stopped_after_five_calls` |
| A report arrives before both kinds of evidence exist | Sent back to the model. | `test_report_before_any_evidence_is_sent_back`, `test_report_without_test_evidence_is_sent_back`, `test_report_without_inspection_is_sent_back_and_the_order_is_the_models_choice` |
| The report says “passed” although a test failed | Never accepted. | `test_report_that_says_passed_when_a_test_failed_is_never_accepted` |
| The quoted evidence lines are not in the real output | Replaced by lines from the real output, and the page says that the app picked them. | `test_invented_evidence_lines_are_replaced_by_lines_from_the_real_output` |
| The test tool times out, or pytest cannot start | Reported as “the tests did not run”, never as a defect. | `test_timeout_is_reported_as_did_not_run`, `test_tests_that_cannot_start_are_not_reported_as_a_defect` |
| The model is slow | Each model call has a timeout (45 s) and the whole run has a deadline (120 s). | `test_each_model_call_gets_a_timeout_that_fits_in_the_time_left`, `test_run_deadline_stops_a_slow_run` |
| The model's reply is cut off, or the model declines | The reply is never acted on. The run stops without a report. | `test_cut_off_reply_is_never_acted_on`, `test_refusal_stops_the_run_without_a_report` |

## How to repeat the hand-checks

Work in a scratch copy, never in the repository itself. The quickest way is a second clone:

```
git clone <this repository's URL> pip-scratch
cd pip-scratch
python -m pip install -r requirements.txt
```

After each edit, undo it with `git restore sample_code` before the next one. These are the results of the first pass (Python 3.12.14, pytest 9.2.0).

| # | Belongs to | Edit in the scratch copy | Command | Result |
|---|---|---|---|---|
| 1 | Starting point | none | `python -m pytest -q` | `2 failed, 11 passed` (`test_average_of_empty_list`, `test_fractional_division`) |
| 2 | Record 1, saved runs 01 and 06 | `sample_code/calculator.py`, line 18: `return a // b` → `return a / b` | `python -m pytest -q tests/test_calculator.py` | `7 passed` |
| 3 | Record 1 (“Yours to decide”) | same edit as in 2 | `python -c "from sample_code.calculator import Calculator; c = Calculator(); print(c.divide(8, 2), c.divide(7, 2), 4.0 == 4)"` | `4.0 3.5 True` |
| 4 | Record 3b, saved run 03 | `sample_code/calculator.py`, line 17: `raise CalculationError("Cannot divide by zero")` → `return 0` | `python -m pytest -q tests/test_calculator.py` | `3 failed, 4 passed` (`test_fractional_division`, `test_division_by_zero`, `test_valid_operation_after_error`) |
| 5 | Saved run 04 | `sample_code/average.py`: add `if not numbers:` and, under it, `raise ValueError("numbers must not be empty")` as the first two lines inside the function | `python -m pytest -q tests/test_average.py` | `3 passed` |
| 6 | Record 2, saved runs 02 and 05 | none | `python -c "from sample_code.task_counter import count_completed; print(count_completed([{'done': True}, {'done': True}, {'done': True}]))"` | `3` (and `2` for two finished tasks) |
| 7 | Record 2 (requirement 1) | none | `python -c "from sample_code.task_counter import count_completed; print(count_completed([{'title': 'no done field'}]))"` | ends with `KeyError: 'done'` |
| 8 | Record 2 (limitation) | none | `python -c "from sample_code.task_counter import count_completed; print(count_completed([{'done': 'no'}]))"` | `1` |
| 9 | Record 1 (the `//` sentence) | none | `python -c "print(-7 // 2, 7 // 2)"` | `-4 3` |

Finally, in the real repository, `python -m pytest checks/test_supplied_files_unchanged.py` must print `10 passed`. It shows that no supplied file was changed along the way.
