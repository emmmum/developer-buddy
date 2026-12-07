# 🕵️ Detective Pip · Bug Detective

A small AI agent for the SSW 625 assignment "Build Your Developer Buddy".

Detective Pip explains why a small classroom Python program passes or fails the unit tests that come with it; Pip does not write new tests and does not change any code. Pip reads the program's written requirements and code, runs those ready-made tests for real, and writes a short case report: what the tests showed, the likely cause, and one idea for you to try.

<p>
  <img src="docs/screenshots/01_home_page.png" width="48%" alt="The home page: a program selector, a request box, and the buttons Run my buddy and Reset">
  <img src="docs/screenshots/04_calculator_report.png" width="48%" alt="A case report for the calculator program, with the real test output and a suggested next step">
</p>

## Try it

**Public app:** <https://developer-pip.streamlit.app/>

**What to click:** leave the program on `calculator` and press **Run my buddy**. Read the activity trace and the case report. Then choose `task_counter` and press **Run my buddy** again to compare a program whose tests all pass.

Nobody needs to log in, install anything or enter a key. If the AI service cannot be reached, **Replay a saved run** at the top of the page shows recorded runs, labeled as replays.

## How Pip works

1. The visitor chooses one of the bundled classroom programs and can edit the request.
2. The app starts a new conversation with the AI model. It sends the prompt in `system_prompt.txt`, the selected program, the request and the limits.
3. The model chooses one action and gives a one-sentence reason: `inspect_case`, `run_checks`, or the final report.
4. The app checks the action (tool name, program, limits). If it is allowed, the app runs the tool and sends the real result back to the model. If not, nothing runs and the model is told why.
5. Steps 3 and 4 repeat. One investigation may use **at most 5 model calls and 4 tool runs**.
6. When the model writes its report, the app compares it with the evidence. Both tools must have returned real results, the test status in the report must equal the real one, and the report must name one of the written requirements. A report that does not fit is sent back to the model. Lines that the model quotes from the test output are shown only if they are in the real output word for word. If they are not, the app picks the excerpt itself and says so.
7. The page shows the activity trace (action, reason, tool result, what happens next) and the report in four parts.

The model makes every decision and writes every explanation. The app runs the tools, enforces the limits and refuses a report that does not match the evidence. Only the bundled programs are ever run. Nothing a visitor types is executed.

## What is in this repository

| Path | What it is |
|---|---|
| `app.py` | The Streamlit page: inputs, activity trace, report, replay, and the limit on live runs. |
| `agent.py` | The controller: the bounded action loop, the checks on each action, the call limits, and the check of the report against the evidence. |
| `model_client.py` | The model integration (Anthropic Claude API): tool definitions, the conversation, and the error messages. |
| `system_prompt.txt` | The main prompt. |
| `tools.py` | **Supplied, unchanged.** The two tools, `inspect_case` and `run_checks`. |
| `sample_code/`, `tests/`, `case_requirements.json`, `pyproject.toml` | **Supplied, unchanged.** The classroom programs, their tests and their written requirements. |
| `saved_runs/` | Six recorded live runs for **Replay a saved run**. |
| `scripts/record_saved_run.py` | Runs one live investigation from the command line and can save it for the replay page. |
| `checks/` | 120 automated checks of the app itself. |
| `docs/` | Design note, scenario checks, report, screenshots and evidence. |
| `requirements.txt` | The tested versions. The starter's file listed only pytest. Streamlit and the Anthropic SDK were added, as the starter's README asks. |
| `.streamlit/config.toml`, `.streamlit/secrets.toml.example` | Page settings, and a template for the local secrets file. |

`checks/test_supplied_files_unchanged.py` compares `tools.py`, `case_requirements.json`, `pyproject.toml`, the three programs and the three test files with SHA-256 fingerprints of the originals. It also fails if a Python file is added to `sample_code/` or `tests/`. So an accidental edit is noticed.

## Run it on your own computer

Python 3.11 or newer is needed. The app was developed on Python 3.12, and the checks also pass on 3.14.

```
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and paste an Anthropic API key into the copy. That file name is in `.gitignore`, so the key is not committed. Then:

```
python -m streamlit run app.py
```

Without a key the page still opens and the replays work. **Run my buddy** then answers "Pip's AI model is not connected".

## Two kinds of tests

| Command | What it runs | Result |
|---|---|---|
| `python -m pytest` | The supplied classroom tests in `tests/`. These are what Pip investigates. | `2 failed, 11 passed`. This is intended: the starter says that some cases do not meet all their requirements. |
| `python -m pytest checks` | The checks of the app itself. | `120 passed` |

The checks in `checks/` need no key and never contact the AI service. A scripted stand-in plays the model, and the real tools run. They show what the app does when the model misbehaves: an unknown tool, another case, a report that says "passed" when a test failed, a timeout, and so on.

## Model, cost and limits

- **Model.** `claude-opus-5-5` with a low effort setting, through the Anthropic API. To use another model, set `ANTHROPIC_MODEL` in the secrets (see the example file).
- **Cost.** A live run usually takes three model calls and about ten seconds. With the default model it cost about 4 US cents when measured on 6 Dec 2026. Check the current prices before relying on this.
- **Limits on live runs.** Each browser session gets 10 live runs. All visitors together get 30 per hour and 100 per day. Cached copies and replays are not counted. The numbers are constants at the top of `app.py`.
- **What the limits do not do.** The counters are kept in the app's memory, so they start again when the app restarts, and a reloaded page counts as a new browser session. The limits for all visitors together are the real protection. A spend limit set in the Anthropic Console is the safer one.
- **Repeated requests.** The same program and request in the same browser session are answered with a copy of the earlier run, labeled "Cached copy", with a button to run again live.

## Saved runs and replays

Each file in `saved_runs/` is the complete record of one real investigation, written by `scripts/record_saved_run.py` exactly as the controller returned it. Only two lines in each file were written by hand: `saved.title` and `saved.note`. The replay page shows the note under the heading "Developers' note, added after reading this run".

To record another one:

```
python scripts/record_saved_run.py task_counter --request "Is this code correct?"
python scripts/record_saved_run.py calculator --save 07_my_run --title "..." --note "..."
```

Without `--save` the run is only printed. The script reads the key from the `ANTHROPIC_API_KEY` environment variable or from `.streamlit/secrets.toml`. It never prints the key and never writes it to the saved file. A run that stopped without a report is not saved.

## Deploying on Streamlit Community Cloud

These are the steps as they were in December 2026. The labels on the site may change.

1. Push this repository to GitHub. It can be public or private.
2. Sign in at [share.streamlit.io](https://share.streamlit.io) with the GitHub account that owns the repository. Only someone with admin rights on the repository can deploy it.
3. Only if the repository is private: click your GitHub username in the upper-left corner and choose **Settings → Linked accounts**. Under "Source control", click **Connect here** and then **Authorize streamlit**. To read a private repository, Streamlit adds a read-only deploy key to it, and GitHub notifies the repository's admins about the new key.
4. Choose **Create app** and then the option for an app that already exists in a GitHub repository.
5. Enter the repository, the branch `main` and the main file path `app.py`. A custom address such as `detective-pip` can be chosen here.
6. Open **Advanced settings**. Choose Python 3.12. Paste this into **Secrets**, with the real key between the quotes:
   ```
   ANTHROPIC_API_KEY = "..."
   ```
7. Deploy. Then open the app's **Settings → Sharing** and choose "This app is public and searchable". An app from a private repository starts out private: only people who were invited can open it, and they have to sign in. An app from a public repository is public from the start.
8. Open the address in a private browser window (signed out). Run `calculator`: the report must say "1 of 7 supplied tests failed (6 passed)". Run `task_counter`: it must say "All 3 supplied tests passed."

Later pushes to `main` update the app. The key can be changed under the app's **Settings → Secrets**. An app that has had no visitors for a while goes to sleep and shows a wake-up button to the next visitor, so open it shortly before it is graded.

## Keys and safety

- The key lives in the platform's Secrets, or in the local `.streamlit/secrets.toml`. It is not in the source code, and the app never asks a visitor for one.
- The key is removed from every error text before it is shown or stored, so it does not appear on the page, in the trace, in a downloaded run or in a saved run.
- A visitor's request is sent to the AI model as text (at most 500 characters). It is never executed, and it cannot change the selected program, the tools or the limits.

## Documents

- [`docs/design_note.md`](docs/design_note.md): the one-page design note.
- [`docs/scenario_checks.md`](docs/scenario_checks.md): the five scenario checks with their evidence.
- [`docs/report.md`](docs/report.md): the submission report.
- [`docs/team_todo.md`](docs/team_todo.md): what the team still has to do before submitting.
- [`docs/video_script.md`](docs/video_script.md): the narration and the plan for the two-minute backup video.

## Team

Team members and their contributions are listed in [`docs/report.md`](docs/report.md).
