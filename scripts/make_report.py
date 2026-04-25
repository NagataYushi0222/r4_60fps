#!/usr/bin/env python3
"""Generate a human-readable report from metrics.json and score.json."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", default="traces/current/metrics.json")
    parser.add_argument("--baseline", default="traces/baseline_cpu100/metrics.json")
    parser.add_argument("--score", default="traces/current/score.json")
    parser.add_argument("--output", default="reports/current_report.md")
    return parser.parse_args()


def resolve(path_text: str) -> Path:
    path = Path(path_text)
    if path.is_absolute():
        return path
    return ROOT / path


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        loaded = json.load(handle)
    if not isinstance(loaded, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return loaded


def fmt(value: Any) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def verdict_text(result: str) -> str:
    if result == "SUCCESS_CANDIDATE":
        return (
            "成功候補です。ユニークフレームは増えていますが、ゲーム内時間と車の移動距離は"
            "baseline_cpu100 付近に留まっています。"
        )
    if result == "FAIL_DOUBLE_SPEED":
        return (
            "失敗です。ユニークフレームが増えていても、ゲーム内時間または車の移動距離が"
            " baseline_cpu100 に対して約2倍で、これは内部60fps化ではなくゲーム2倍速化です。"
        )
    if result == "NEEDS_ADDRESS_WATCHES":
        return (
            "VSync取得は成功していますが、game_timer と車座標の address watches が未設定です。"
            "この結果はまだ60fps成功判定にも2倍速失敗判定にも使いません。"
        )
    if result == "FAIL_EMULATION_SPEED":
        return "失敗です。Emulation speed 100% または fast-forward 無効の前提に反しています。"
    if result == "FAIL_CRASH":
        return "失敗です。テスト中にクラッシュしています。"
    if result == "FAIL_INPUT":
        return "失敗です。固定入力が機能したことを確認できません。"
    if result == "FAIL_NO_FRAME_INCREASE":
        return "失敗です。通常速度は保てていますが、ユニークフレームが十分に増えていません。"
    if result == "FAIL_BAD_TIMING":
        return "失敗です。ゲーム時間または車の移動距離が baseline_cpu100 から外れています。"
    if result == "PARTIAL":
        return "部分成功です。通常速度は近いものの、フレーム比率が期待範囲から外れています。"
    return "失敗です。判定に必要な情報が不足しているか、未知の状態です。"


def make_report(
    metrics: dict[str, Any],
    baseline: dict[str, Any],
    score: dict[str, Any],
    metrics_path: Path,
    baseline_path: Path,
    score_path: Path,
) -> str:
    result = str(score.get("result", "FAIL_UNKNOWN"))
    generated_at = datetime.now().astimezone().isoformat(timespec="seconds")
    reasons = score.get("reasons", [])
    if not isinstance(reasons, list):
        reasons = [str(reasons)]

    rows = [
        ("Result", result),
        ("CPU clock percent", score.get("cpu_clock_percent")),
        ("Emulation speed percent", score.get("emulation_speed_percent")),
        ("Fast-forward", score.get("fast_forward")),
        ("Measurement status", score.get("measurement_status")),
        ("GPU render updates status", score.get("gpu_render_updates_status")),
        ("Game time ratio vs CPU100", score.get("game_time_ratio_vs_cpu100")),
        ("Car distance ratio vs CPU100", score.get("car_distance_ratio_vs_cpu100")),
        ("Unique frame ratio vs CPU100", score.get("unique_frame_ratio_vs_cpu100")),
        ("Crashed", score.get("crashed")),
        ("Input worked", score.get("input_worked")),
    ]
    metric_rows = [
        ("duration_real_seconds", metrics.get("duration_real_seconds")),
        ("duration_game_seconds", metrics.get("duration_game_seconds")),
        ("car_distance", metrics.get("car_distance")),
        ("unique_frames", metrics.get("unique_frames")),
        ("vblank_count", metrics.get("vblank_count")),
        ("expected_psx_seconds", metrics.get("expected_psx_seconds")),
        ("gpu_render_updates", metrics.get("gpu_render_updates")),
        (
            "gpu_render_updates_status",
            metrics.get("gpu_render_updates_status") or score.get("gpu_render_updates_status"),
        ),
    ]
    baseline_rows = [
        ("duration_game_seconds", baseline.get("duration_game_seconds")),
        ("car_distance", baseline.get("car_distance")),
        ("unique_frames", baseline.get("unique_frames")),
        ("vblank_count", baseline.get("vblank_count")),
    ]

    lines = [
        "# Current Attempt Report",
        "",
        f"- Generated: {generated_at}",
        f"- Metrics: `{metrics_path.relative_to(ROOT)}`",
        f"- Baseline: `{baseline_path.relative_to(ROOT)}`",
        f"- Score: `{score_path.relative_to(ROOT)}`",
        "",
        "## Verdict",
        "",
        verdict_text(result),
        "",
        "## Score Summary",
        "",
        "| Field | Value |",
        "|---|---:|",
    ]
    for name, value in rows:
        lines.append(f"| {name} | {fmt(value)} |")

    lines.extend(["", "## Reasons", ""])
    if reasons:
        lines.extend(f"- {reason}" for reason in reasons)
    else:
        lines.append("- No reasons were recorded.")

    lines.extend(["", "## Current Metrics", "", "| Field | Value |", "|---|---:|"])
    for name, value in metric_rows:
        lines.append(f"| {name} | {fmt(value)} |")

    lines.extend(["", "## Baseline CPU100 Metrics", "", "| Field | Value |", "|---|---:|"])
    for name, value in baseline_rows:
        lines.append(f"| {name} | {fmt(value)} |")

    lines.extend(
        [
            "",
            "## Next Action",
            "",
            "PCSX-Redux 側では Emulation speed 100% と fast-forward 無効を維持し、固定ステートと固定入力で `dofile(\"lua/r4_trace.lua\")` を実行してください。",
            "実アドレスの推測や60fpsパッチ候補の作成は、判定ループが安定してから行います。",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    metrics_path = resolve(args.metrics)
    baseline_path = resolve(args.baseline)
    score_path = resolve(args.score)
    output_path = resolve(args.output)

    try:
        metrics = load_json(metrics_path)
        baseline = load_json(baseline_path)
        score = load_json(score_path)
        report = make_report(metrics, baseline, score, metrics_path, baseline_path, score_path)
    except Exception as exc:
        print(f"make_report.py: {exc}", file=sys.stderr)
        return 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")
    print(f"Wrote {output_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
