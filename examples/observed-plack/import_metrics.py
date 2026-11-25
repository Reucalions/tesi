"""Build new read-only metric reports from selected immutable historical runs."""

import argparse
import json
from pathlib import Path

from thesis_agents.observability.historical import summarize_saved_run
from thesis_agents.observability.summary import write_summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="append", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--registry", type=Path)
    parser.add_argument("--scope", default="historical_integration")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=False)
    results = []
    for root in args.run:
        summary = summarize_saved_run(root, scope=args.scope)
        write_summary(summary, args.output / (summary["run_id"] + ".json"), registry=args.registry)
        results.append(
            dict(
                run_id=summary["run_id"],
                mode=summary["mode"],
                tenant=summary["tenant"],
                tool_calls=summary["tool_calls"],
                llm_calls=summary["llm_calls"],
                coverage=summary["coverage"],
            )
        )
    print(json.dumps(results))


if __name__ == "__main__":
    main()
