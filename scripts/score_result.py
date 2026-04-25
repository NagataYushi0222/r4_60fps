#!/usr/bin/env python3
"""Score an R4 trace metrics file against the CPU100 baseline."""

from __future__ import annotations

import argparse
import copy
import json
import math
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]

DEFAULT_THRESHOLDS: dict[str, Any] = {
    "allowed_cpu_clock_percent": {"min": 100, "max": 300},
    "required_emulation_speed_percent": 100,
    "fast_forward_allowed": False,
    "game_time_ratio_vs_cpu100": {"min": 0.95, "max": 1.05},
    "car_distance_ratio_vs_cpu100": {"min": 0.90, "max": 1.10},
    "unique_frame_ratio_vs_cpu100": {"success_min": 1.70, "success_max": 2.30},
    "double_speed_failure": {"game_time_ratio_min": 1.70, "car_distance_ratio_min": 1.50},
    "crash_allowed": False,
    "input_required": True,
}

VALID_RESULTS = {
    "SUCCESS_CANDIDATE",
    "PARTIAL",
    "NEEDS_ADDRESS_WATCHES",
    "FAIL_DOUBLE_SPEED",
    "FAIL_EMULATION_SPEED",
    "FAIL_CRASH",
    "FAIL_INPUT",
    "FAIL_NO_FRAME_INCREASE",
    "FAIL_BAD_TIMING",
    "FAIL_UNKNOWN",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", default="traces/current/metrics.json")
    parser.add_argument("--baseline", default="traces/baseline_cpu100/metrics.json")
    parser.add_argument("--thresholds", default="config/thresholds.yaml")
    parser.add_argument("--output", default="traces/current/score.json")
    return parser.parse_args()


def resolve(path_text: str) -> Path:
    path = Path(path_text)
    if path.is_absolute():
        return path
    return ROOT / path


def parse_scalar(value: str) -> Any:
    value = value.strip()
    if value in {"", "null", "Null", "NULL", "~"}:
        return None
    if value in {"true", "True", "TRUE"}:
        return True
    if value in {"false", "False", "FALSE"}:
        return False
    if (value.startswith('"') and value.endswith('"')) or (
        value.startswith("'") and value.endswith("'")
    ):
        return value[1:-1]
    try:
        if any(marker in value for marker in (".", "e", "E")):
            return float(value)
        return int(value)
    except ValueError:
        return value


def load_simple_yaml(path: Path) -> dict[str, Any]:
    root: dict[str, Any] = {}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        text = line.strip()
        if ":" not in text:
            continue
        key, raw_value = text.split(":", 1)
        key = key.strip()
        raw_value = raw_value.strip()
        while stack and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        if raw_value == "":
            child: dict[str, Any] = {}
            parent[key] = child
            stack.append((indent, child))
        else:
            parent[key] = parse_scalar(raw_value)
    return root


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_thresholds(path: Path) -> dict[str, Any]:
    if not path.exists():
        return copy.deepcopy(DEFAULT_THRESHOLDS)
    try:
        import yaml  # type: ignore

        loaded = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except Exception:
        loaded = load_simple_yaml(path)
    if isinstance(loaded, dict) and "thresholds" in loaded:
        loaded = loaded["thresholds"]
    if not isinstance(loaded, dict):
        loaded = {}
    return deep_merge(DEFAULT_THRESHOLDS, loaded)


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        loaded = json.load(handle)
    if not isinstance(loaded, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return loaded


def numeric(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)) and math.isfinite(float(value)):
        return float(value)
    return None


def first_number(mapping: dict[str, Any], names: tuple[str, ...]) -> float | None:
    for name in names:
        value = numeric(mapping.get(name))
        if value is not None:
            return value
    return None


def divide(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or denominator is None or denominator == 0:
        return None
    return numerator / denominator


def ratio(
    metrics: dict[str, Any],
    baseline: dict[str, Any],
    ratio_name: str,
    metric_names: tuple[str, ...],
    baseline_names: tuple[str, ...] | None = None,
) -> float | None:
    provided = numeric(metrics.get(ratio_name))
    if provided is not None:
        return provided
    baseline_names = baseline_names or metric_names
    return divide(first_number(metrics, metric_names), first_number(baseline, baseline_names))


def rounded(value: float | None) -> float | None:
    if value is None:
        return None
    return round(value, 6)


def in_range(value: float | None, minimum: float, maximum: float) -> bool:
    return value is not None and minimum <= value <= maximum


def truthy_false(value: Any) -> bool:
    if isinstance(value, bool):
        return value is False
    return False


def build_score(
    metrics: dict[str, Any],
    baseline: dict[str, Any],
    thresholds: dict[str, Any],
    metrics_path: Path,
    baseline_path: Path,
) -> dict[str, Any]:
    reasons: list[str] = []

    game_ratio = ratio(
        metrics,
        baseline,
        "game_time_ratio_vs_cpu100",
        ("duration_game_seconds", "game_time_seconds"),
    )
    car_ratio = ratio(
        metrics,
        baseline,
        "car_distance_ratio_vs_cpu100",
        ("car_distance", "car_distance_meters"),
    )
    unique_ratio = ratio(
        metrics,
        baseline,
        "unique_frame_ratio_vs_cpu100",
        ("unique_frames", "unique_frame_count"),
    )

    cpu_clock = first_number(metrics, ("cpu_clock_percent",))
    emulation_speed = first_number(metrics, ("emulation_speed_percent",))
    fast_forward = metrics.get("fast_forward", False)
    crashed = metrics.get("crashed", False)
    input_worked = metrics.get("input_worked", True)
    measurement_status = metrics.get("measurement_status")
    gpu_render_updates_status = metrics.get("gpu_render_updates_status")

    allowed_cpu = thresholds["allowed_cpu_clock_percent"]
    required_emulation_speed = thresholds["required_emulation_speed_percent"]
    game_limits = thresholds["game_time_ratio_vs_cpu100"]
    car_limits = thresholds["car_distance_ratio_vs_cpu100"]
    frame_limits = thresholds["unique_frame_ratio_vs_cpu100"]
    double_limits = thresholds["double_speed_failure"]

    result = "FAIL_UNKNOWN"

    if cpu_clock is None:
        reasons.append("cpu_clock_percent is missing.")
    elif not in_range(cpu_clock, allowed_cpu["min"], allowed_cpu["max"]):
        reasons.append(
            f"CPU clock {cpu_clock:g}% is outside the allowed range "
            f"{allowed_cpu['min']}-{allowed_cpu['max']}%."
        )
        result = "FAIL_BAD_TIMING"

    if emulation_speed != required_emulation_speed:
        reasons.append(
            f"Emulation speed must be {required_emulation_speed}%, got {emulation_speed}%."
        )
        result = "FAIL_EMULATION_SPEED"
    elif fast_forward is not False and thresholds.get("fast_forward_allowed") is False:
        reasons.append("Fast-forward is enabled or not explicitly false.")
        result = "FAIL_EMULATION_SPEED"
    elif crashed is True and thresholds.get("crash_allowed") is False:
        reasons.append("The run crashed.")
        result = "FAIL_CRASH"
    elif thresholds.get("input_required") is True and input_worked is not True:
        reasons.append("Input did not work or was not confirmed.")
        result = "FAIL_INPUT"
    elif measurement_status == "address_watches_not_configured":
        reasons.append(
            "VSync tracing worked, but game timer and car-position address watches "
            "are not configured yet."
        )
        reasons.append(
            "This run cannot be classified as SUCCESS_CANDIDATE or FAIL_DOUBLE_SPEED "
            "until game_time and car_distance metrics are available."
        )
        if gpu_render_updates_status != "configured":
            reasons.append(
                "gpu_render_updates is not configured as a real render-update counter "
                "and must not be treated as unique frames."
            )
        result = "NEEDS_ADDRESS_WATCHES"
    else:
        double_game = (
            game_ratio is not None and game_ratio >= double_limits["game_time_ratio_min"]
        )
        double_car = (
            car_ratio is not None and car_ratio >= double_limits["car_distance_ratio_min"]
        )
        if double_game or double_car:
            if double_game:
                reasons.append(
                    "Game time advanced near double speed "
                    f"({game_ratio:.3f}x vs baseline_cpu100)."
                )
            if double_car:
                reasons.append(
                    "Car distance advanced near double speed "
                    f"({car_ratio:.3f}x vs baseline_cpu100)."
                )
            if unique_ratio is not None:
                reasons.append(
                    "Unique frames are not enough for success when game speed is wrong "
                    f"({unique_ratio:.3f}x unique-frame ratio)."
                )
            result = "FAIL_DOUBLE_SPEED"
        elif game_ratio is None or car_ratio is None or unique_ratio is None:
            missing = []
            if game_ratio is None:
                missing.append("game_time_ratio_vs_cpu100")
            if car_ratio is None:
                missing.append("car_distance_ratio_vs_cpu100")
            if unique_ratio is None:
                missing.append("unique_frame_ratio_vs_cpu100")
            reasons.append("Missing required ratios: " + ", ".join(missing) + ".")
            result = "FAIL_UNKNOWN"
        elif not in_range(game_ratio, game_limits["min"], game_limits["max"]):
            reasons.append(
                "Game time ratio is outside the normal-speed window "
                f"({game_ratio:.3f}x, expected {game_limits['min']}-{game_limits['max']})."
            )
            result = "FAIL_BAD_TIMING"
        elif not in_range(car_ratio, car_limits["min"], car_limits["max"]):
            reasons.append(
                "Car distance ratio is outside the normal-speed window "
                f"({car_ratio:.3f}x, expected {car_limits['min']}-{car_limits['max']})."
            )
            result = "FAIL_BAD_TIMING"
        elif unique_ratio < frame_limits["success_min"]:
            reasons.append(
                "Unique frame ratio did not increase enough "
                f"({unique_ratio:.3f}x, need at least {frame_limits['success_min']})."
            )
            result = "FAIL_NO_FRAME_INCREASE"
        elif unique_ratio > frame_limits["success_max"]:
            reasons.append(
                "Unique frame ratio is above the expected 60fps window "
                f"({unique_ratio:.3f}x, expected at most {frame_limits['success_max']})."
            )
            result = "PARTIAL"
        else:
            reasons.append(
                "Unique frames increased while game time and car distance stayed near baseline."
            )
            result = "SUCCESS_CANDIDATE"

    if result not in VALID_RESULTS:
        result = "FAIL_UNKNOWN"

    return {
        "schema_version": 1,
        "result": result,
        "cpu_clock_percent": rounded(cpu_clock),
        "emulation_speed_percent": rounded(emulation_speed),
        "fast_forward": bool(fast_forward),
        "measurement_status": measurement_status,
        "gpu_render_updates_status": gpu_render_updates_status or "not_configured",
        "game_time_ratio_vs_cpu100": rounded(game_ratio),
        "car_distance_ratio_vs_cpu100": rounded(car_ratio),
        "unique_frame_ratio_vs_cpu100": rounded(unique_ratio),
        "crashed": bool(crashed),
        "input_worked": bool(input_worked),
        "metrics_path": str(metrics_path.relative_to(ROOT)),
        "baseline_path": str(baseline_path.relative_to(ROOT)),
        "reasons": reasons,
    }


def main() -> int:
    args = parse_args()
    metrics_path = resolve(args.metrics)
    baseline_path = resolve(args.baseline)
    thresholds_path = resolve(args.thresholds)
    output_path = resolve(args.output)

    try:
        metrics = load_json(metrics_path)
        baseline = load_json(baseline_path)
        thresholds = load_thresholds(thresholds_path)
        score = build_score(metrics, baseline, thresholds, metrics_path, baseline_path)
    except Exception as exc:
        print(f"score_result.py: {exc}", file=sys.stderr)
        return 1

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(score, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(score["result"])
    for reason in score["reasons"]:
        print(f"- {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
