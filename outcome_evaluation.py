"""Execute predicted MCP calls and grade their returned outcomes."""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from evaluation import grade_prediction


def outcome_matches(expected: Any, actual: Any) -> bool:
    """Return whether an actual result contains the expected nested subset."""
    if isinstance(expected, dict):
        return isinstance(actual, dict) and all(
            key in actual and outcome_matches(value, actual[key])
            for key, value in expected.items()
        )
    return expected == actual


async def evaluate_outcomes(
    cases: list[dict[str, Any]],
    predictor: Callable[[str], dict[str, Any]],
    session: Any,
) -> dict[str, Any]:
    """Execute predicted calls through an MCP session and grade final outcomes."""
    details: list[dict[str, Any]] = []
    for case in cases:
        prediction = predictor(case["prompt"])
        prediction_grade = grade_prediction(case["expected"], prediction)
        attempted = prediction.get("tool") is not None
        execution_success: bool | None = None
        execution_error: str | None = None
        actual_outcome: Any = None

        if attempted:
            try:
                result = await session.call_tool(
                    prediction["tool"], prediction.get("arguments", {})
                )
                execution_success = not result.isError
                if execution_success:
                    actual_outcome = json.loads(result.content[0].text)
                else:
                    execution_error = result.content[0].text
            except Exception as exc:  # Keep one bad call from ending the benchmark.
                execution_success = False
                execution_error = str(exc)

        expected_outcome = case.get("expected_outcome")
        outcome_correct = outcome_matches(expected_outcome, actual_outcome)
        end_to_end_success = prediction_grade["task_success"] and outcome_correct
        details.append(
            {
                "id": case["id"],
                "prediction": prediction,
                "attempted": attempted,
                "execution_success": execution_success,
                "execution_error": execution_error,
                "actual_outcome": actual_outcome,
                "outcome_correct": outcome_correct,
                "end_to_end_success": end_to_end_success,
            }
        )

    attempted_results = [detail for detail in details if detail["attempted"]]
    tool_cases = [
        detail
        for case, detail in zip(cases, details, strict=True)
        if case["expected"]["tool"] is not None
    ]
    return {
        "summary": {
            "total_cases": len(details),
            "attempted_tool_calls": len(attempted_results),
            "tool_execution_success_rate": sum(
                detail["execution_success"] for detail in attempted_results
            )
            / len(attempted_results),
            "outcome_accuracy": sum(
                detail["outcome_correct"] for detail in tool_cases
            )
            / len(tool_cases),
            "end_to_end_success_rate": sum(
                detail["end_to_end_success"] for detail in details
            )
            / len(details),
        },
        "cases": details,
    }
