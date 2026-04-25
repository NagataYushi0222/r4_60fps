#!/usr/bin/env python3
"""Run one R4 experiment loop from metrics to score and report."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("semi", "auto"), default="semi")
    parser.add_argument("--metrics", default="traces/current/metrics.json")
    parser.add_argument("--baseline", default="traces/baseline_cpu100/metrics.json")
    parser.add_argument("--score", default="traces/current/score.json")
    parser.add_argument("--report", default="reports/current_report.md")
    parser.add_argument("--pcsx-run", action="store_true", help="Pass -run to PCSX-Redux in auto mode.")
    parser.add_argument("--pcsx-testmode", action="store_true")
    return parser.parse_args()


def resolve(path_text: str) -> Path:
    path = Path(path_text)
    if path.is_absolute():
        return path
    return ROOT / path


def run(command: list[str]) -> int:
    print(" ".join(command))
    return subprocess.run(command, cwd=ROOT, check=False).returncode


def ensure_scaffold() -> None:
    for rel in (
        "patches/active",
        "patches/candidates",
        "patches/rejected",
        "traces/current",
        "reports",
        "lua",
    ):
        (ROOT / rel).mkdir(parents=True, exist_ok=True)


def main() -> int:
    args = parse_args()
    ensure_scaffold()

    metrics_path = resolve(args.metrics)
    baseline_path = resolve(args.baseline)
    score_path = resolve(args.score)
    report_path = resolve(args.report)

    if args.mode == "auto":
        pcsx_command = [
            sys.executable,
            "scripts/run_pcsx_redux.py",
            "--lua",
            "lua/r4_trace.lua",
        ]
        if args.pcsx_run:
            pcsx_command.append("--run")
        if args.pcsx_testmode:
            pcsx_command.append("--testmode")
        code = run(pcsx_command)
        if code != 0:
            return code
    elif not metrics_path.exists():
        print(
            "Semi-automatic mode needs metrics first. In PCSX-Redux, load the game/state "
            "and run: dofile(\"lua/r4_trace.lua\")",
            file=sys.stderr,
        )
        return 2

    score_code = run(
        [
            sys.executable,
            "scripts/score_result.py",
            "--metrics",
            str(metrics_path.relative_to(ROOT)),
            "--baseline",
            str(baseline_path.relative_to(ROOT)),
            "--output",
            str(score_path.relative_to(ROOT)),
        ]
    )
    if score_code != 0:
        return score_code

    report_code = run(
        [
            sys.executable,
            "scripts/make_report.py",
            "--metrics",
            str(metrics_path.relative_to(ROOT)),
            "--baseline",
            str(baseline_path.relative_to(ROOT)),
            "--score",
            str(score_path.relative_to(ROOT)),
            "--output",
            str(report_path.relative_to(ROOT)),
        ]
    )
    if report_code != 0:
        return report_code

    score = json.loads(score_path.read_text(encoding="utf-8"))
    print(f"Attempt result: {score.get('result')}")
    print(f"Report: {report_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
