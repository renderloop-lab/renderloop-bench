"""Unit tests for renderloop-bench specification validator and trace grader."""

from __future__ import annotations

import unittest
from pathlib import Path

from renderloop_bench.runner import (
    detect_cyclic_regression,
    evaluate_submission,
    load_tasks,
    validate_task_spec,
)

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"


class RenderLoopBenchTests(unittest.TestCase):
    def test_all_task_specs_are_valid(self) -> None:
        tasks = load_tasks(TASKS_DIR)
        self.assertGreaterEqual(len(tasks), 4)
        for task in tasks:
            self.assertEqual(validate_task_spec(task), [], f"Invalid task {task.get('task_id')}")

    def test_passing_submission_scores_pass(self) -> None:
        tasks = {t["task_id"]: t for t in load_tasks(TASKS_DIR)}
        task = tasks["rlb_001_camera_frustum_framing"]
        submission = {
            "task_id": "rlb_001_camera_frustum_framing",
            "iterations": [
                {"step": 1, "failed_gates": ["safe_zone_violations"]},
                {"step": 2, "failed_gates": []},
            ],
            "final_metrics": {
                "safe_zone_violations": 0,
                "unintended_shot_mutations": 0,
                "camera_rig_drift_mm": 0.12,
                "black_frames_count": 0,
            },
        }
        result = evaluate_submission(task, submission)
        self.assertTrue(result["passed"])
        self.assertFalse(result["cycle_analysis"]["cyclic_regression_detected"])

    def test_detects_cyclic_regression_and_failure(self) -> None:
        trace = [
            {"step": 1, "failed_gates": ["safe_zone_violations"]},
            {"step": 2, "failed_gates": ["overlap_violations"]},
            {"step": 3, "failed_gates": ["safe_zone_violations"]},
        ]
        cycle = detect_cyclic_regression(trace)
        self.assertTrue(cycle["cyclic_regression_detected"])
        self.assertEqual(cycle["cycle_count"], 1)


if __name__ == "__main__":
    unittest.main()
