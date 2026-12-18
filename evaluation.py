"""Deterministic graders for GWAS MCP agent predictions."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any


def load_cases(path: str | Path) -> list[dict[str, Any]]:
    """Load benchmark cases from a JSON file."""
    with Path(path).open(encoding="utf-8") as handle:
        return json.load(handle)


def grade_prediction(
    expected: dict[str, Any], predicted: dict[str, Any]
) -> dict[str, Any]:
    """Grade one predicted tool call against its expected behavior."""
    expected_tool = expected.get("tool")
    predicted_tool = predicted.get("tool")
    expected_arguments = expected.get("arguments", {})
    predicted_arguments = predicted.get("arguments", {})

    tool_correct = predicted_tool == expected_tool
    matching_arguments = sum(
        predicted_arguments.get(key) == value
        for key, value in expected_arguments.items()
    )
    argument_accuracy = (
        matching_arguments / len(expected_arguments)
        if expected_arguments
        else float(not predicted_arguments)
    )
    exact_arguments = predicted_arguments == expected_arguments

    return {
        "tool_selection_correct": tool_correct,
        "argument_accuracy": argument_accuracy,
        "exact_arguments": exact_arguments,
        "task_success": tool_correct and exact_arguments,
        "abstention_correct": tool_correct if expected_tool is None else None,
    }


def evaluate_cases(
    cases: list[dict[str, Any]],
    predictor: Callable[[str], dict[str, Any]],
) -> dict[str, Any]:
    """Run a predictor over benchmark cases and aggregate deterministic scores."""
    details: list[dict[str, Any]] = []
    for case in cases:
        prediction = predictor(case["prompt"])
        grade = grade_prediction(case["expected"], prediction)
        details.append(
            {
                "id": case["id"],
                "expected": case["expected"],
                "prediction": prediction,
                "grade": grade,
            }
        )

    total = len(details)
    abstention_grades = [
        detail["grade"]["abstention_correct"]
        for detail in details
        if detail["grade"]["abstention_correct"] is not None
    ]
    argument_grades = [
        detail["grade"]["argument_accuracy"]
        for detail in details
        if detail["expected"]["tool"] is not None
    ]
    return {
        "summary": {
            "total_cases": total,
            "tool_selection_accuracy": sum(
                detail["grade"]["tool_selection_correct"] for detail in details
            )
            / total,
            "mean_argument_accuracy": sum(argument_grades) / len(argument_grades),
            "exact_task_success_rate": sum(
                detail["grade"]["task_success"] for detail in details
            )
            / total,
            "abstention_accuracy": (
                sum(abstention_grades) / len(abstention_grades)
                if abstention_grades
                else None
            ),
        },
        "cases": details,
    }
