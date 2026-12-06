# Design note · Detective Pip

**Buddy:** Detective Pip. **Main identity:** Bug Detective. **Intended user:** a beginner with a small Python program, its written requirements and a few tests.

## The two tools

Both are the supplied functions in `tools.py`, unchanged. Each takes a case ID. The model can only ask for a tool. The app runs it.

- `inspect_case` returns the written requirements, the source code and the supplied tests.
- `run_checks` runs the supplied tests and returns the pytest command, exit code and output.

## Workflow

1. The visitor chooses a bundled program and can edit the request.
2. The app sends the model the prompt, the program, the request and the limits.
3. The model chooses one action and gives a one-sentence reason: a tool, or the final report.
4. The app checks the action. If allowed, it runs the tool and sends the real result back. If not, nothing runs and the model is told why.
5. Steps 3 and 4 repeat, within **5 model calls and 4 tool runs**.
6. A report is accepted only if both tools have returned results, its test status equals the real one, and it names a written requirement. Otherwise it goes back to the model.
7. The page shows the activity trace and the four-part report.

## What the developer must decide

- **The requirements.** Asked to make division by zero return 0, Pip pointed to requirement 4 and left rewriting it to the developer.
- **Acceptable changes.** With `a / b`, `divide(8, 2)` returns `4.0`. Whether that is fine where the requirement says 4 is the developer's call.
- **Whether the evidence supports the finding.** A failing test is a fact ("Observed"). The cause Pip names is its reading of the code, and its fix is untested ("Suggestion").

## Prompt and personality

The prompt is in `system_prompt.txt`: purpose, tools, evidence rules, personality, report format. It names none of the bundled programs. Personality changes the wording only. The app reads the test status from pytest's exit code and summary line, sends back a report whose status differs, and shows quoted lines only if they are in the real output. "Case solved" is Pip's voice. `1 failed, 6 passed` is pytest's.
