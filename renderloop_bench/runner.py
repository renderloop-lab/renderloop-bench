"""Deterministic task validator, scorecard evaluator, and cyclic-regression detector."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REQUIRED_TASK_FIELDS = {
    "task_id",
    "category",
    "title",
    "horizon_steps",
    "target_stack",
    "invariants",
    "failure_mode_tested",
}


def load_tasks(tasks_dir: Path) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    for path in sorted(tasks_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        tasks.append(data)
    return tasks


def validate_task_spec(task: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    missing = REQUIRED_TASK_FIELDS - set(task.keys())
    if missing:
        errors.append(f"missing required keys: {sorted(missing)}")
    if not isinstance(task.get("invariants"), dict) or not task["invariants"]:
        errors.append("invariants must be a non-empty object")
    if isinstance(task.get("horizon_steps"), int) and task["horizon_steps"] < 1:
        errors.append("horizon_steps must be >= 1")
    return errors


def detect_cyclic_regression(trace_steps: list[dict[str, Any]]) -> dict[str, Any]:
    """Detect whether an agent oscillates between repeated failure signatures."""
    seen: dict[tuple[str, ...], int] = {}
    cycles: list[dict[str, Any]] = []
    for idx, step in enumerate(trace_steps):
        sig = tuple(sorted(str(x) for x in step.get("failed_gates", [])))
        if not sig:
            continue
        if sig in seen:
            cycles.append(
                {
                    "first_iteration": seen[sig],
                    "repeated_iteration": idx,
                    "signature": list(sig),
                }
            )
        else:
            seen[sig] = idx
    return {
        "cyclic_regression_detected": len(cycles) > 0,
        "cycle_count": len(cycles),
        "cycles": cycles,
    }


def evaluate_submission(task: dict[str, Any], submission: dict[str, Any]) -> dict[str, Any]:
    """Score a candidate run trace against the task's deterministic invariants."""
    invariants = task["invariants"]
    final_metrics = submission.get("final_metrics", {})
    trace = submission.get("iterations", [])

    gate_results: list[dict[str, Any]] = []
    for key, rule in invariants.items():
        observed = final_metrics.get(key)
        passed = False
        if isinstance(rule, dict):
            if "eq" in rule:
                passed = observed == rule["eq"]
            elif "max" in rule and observed is not None:
                passed = float(observed) <= float(rule["max"])
            elif "min" in rule and observed is not None:
                passed = float(observed) >= float(rule["min"])
        else:
            passed = observed == rule
        gate_results.append(
            {"invariant": key, "rule": rule, "observed": observed, "passed": passed}
        )

    cycle_info = detect_cyclic_regression(trace)
    all_passed = all(g["passed"] for g in gate_results)
    within_budget = len(trace) <= int(task["horizon_steps"])

    return {
        "task_id": task["task_id"],
        "iterations_used": len(trace),
        "horizon_budget": task["horizon_steps"],
        "within_budget": within_budget,
        "gates": gate_results,
        "cycle_analysis": cycle_info,
        "passed": all_passed and within_budget,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="renderloop-bench",
        description="Validate RenderLoop benchmark tasks or grade an agent repair trace.",
    )
    parser.add_argument(
        "--tasks-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "tasks",
        help="Directory containing benchmark task JSON specifications.",
    )
    parser.add_argument("--list", action="store_true", help="List available benchmark tasks.")
    parser.add_argument("--validate", action="store_true", help="Validate all task specifications.")
    parser.add_argument(
        "--evaluate",
        type=Path,
        default=None,
        help="Path to a candidate trace JSON file to evaluate.",
    )
    args = parser.parse_args(argv)

    tasks = load_tasks(args.tasks_dir)
    if args.list:
        for t in tasks:
            print(f"{t['task_id']}  [{t['category']}]  budget={t['horizon_steps']}  {t['title']}")
        return 0

    if args.validate:
        all_ok = True
        for t in tasks:
            errs = validate_task_spec(t)
            if errs:
                all_ok = False
                print(f"FAIL {t.get('task_id', '<unknown>')}: {errs}")
            else:
                print(f"OK   {t['task_id']}")
        return 0 if all_ok else 1

    if args.evaluate is not None:
        submission = json.loads(args.evaluate.read_text(encoding="utf-8"))
        task_map = {t["task_id"]: t for t in tasks}
        task_id = submission.get("task_id")
        if task_id not in task_map:
            print(f"Unknown task_id: {task_id}", file=sys.stderr)
            return 2
        result = evaluate_submission(task_map[task_id], submission)
        print(json.dumps(result, indent=2))
        return 0 if result["passed"] else 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
