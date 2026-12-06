"""Run one real investigation from the command line, and optionally save it for the "Replay a saved run" page.

    python scripts/record_saved_run.py calculator
    python scripts/record_saved_run.py task_counter --request "Is this code correct?"
    python scripts/record_saved_run.py calculator --save 01_calculator --title "..." --note "..."

Without --save the run is only printed. With --save, the complete record is
written to saved_runs/NAME.json exactly as the controller returned it, so a
replay in the app shows what really happened in that run and nothing else.

The API key is read from the ANTHROPIC_API_KEY environment variable or from
.streamlit/secrets.toml. It is never printed and never written to the saved file.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import agent  # noqa: E402
import model_client  # noqa: E402


def load_setting(name, default=""):
    if os.environ.get(name):
        return os.environ[name]
    secrets_file = ROOT / ".streamlit" / "secrets.toml"
    if secrets_file.exists():
        return str(tomllib.loads(secrets_file.read_text(encoding="utf-8")).get(name, default))
    return default


def show_step(kind, payload):
    if kind == "model_call":
        print(f"  ... model call {payload['number']} of {agent.MAX_MODEL_CALLS}", flush=True)
    elif kind == "step":
        print(f"  [{payload['number']}] {payload['action']} -> {payload['status']}", flush=True)
        if payload["reason"]:
            print(f"      reason: {payload['reason']}")
        print(f"      result: {payload['result']}")
        print(f"      next:   {payload['next']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("case_id", help="calculator, task_counter or average")
    parser.add_argument("--request", default=agent.DEFAULT_REQUEST)
    parser.add_argument("--model", default=load_setting("ANTHROPIC_MODEL", model_client.DEFAULT_MODEL))
    parser.add_argument("--effort", default="auto", help="auto (the app's choice), low, medium, high, or none")
    parser.add_argument("--save", metavar="NAME", help="write saved_runs/NAME.json")
    parser.add_argument("--title", default="", help="title shown on the 'Replay a saved run' page")
    parser.add_argument("--note", default="", help="what to look for in this saved run")
    arguments = parser.parse_args()

    effort = model_client.effort_for(arguments.model) if arguments.effort == "auto" else arguments.effort
    effort = None if effort == "none" else effort
    session = model_client.ClaudeSession(load_setting("ANTHROPIC_API_KEY"), arguments.model, effort)
    print(f"case={arguments.case_id} model={arguments.model} effort={effort}")
    print(f"request: {arguments.request}")
    record = agent.run_investigation(arguments.case_id, arguments.request, session, on_event=show_step)

    print(f"\noutcome: {record['outcome']} in {record['duration_seconds']}s, used {record['used']}")
    print(f"token usage: {record['usage']}")
    for note in record["notes"]:
        print(f"note: {note}")
    if record["problem"]:
        print("problem:", json.dumps(record["problem"], indent=2))
    if record["report"]:
        print("report:", json.dumps(record["report"], indent=2, ensure_ascii=False))

    if arguments.save:
        if record["outcome"] != "report":
            sys.exit("Not saved: the run stopped without a report, so there is nothing honest to replay.")
        record["saved"] = {
            "title": arguments.title or f"{arguments.case_id}: {record['request']}",
            "note": arguments.note,
            "recorded_by": "scripts/record_saved_run.py (a real run against the live model)",
        }
        target = ROOT / "saved_runs" / f"{arguments.save}.json"
        target.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"saved to {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
