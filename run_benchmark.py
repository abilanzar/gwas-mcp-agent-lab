"""Run the zero-cost keyword baseline against the curated benchmark cases."""

from __future__ import annotations

from baseline_agent import keyword_baseline
from evaluation import evaluate_cases, load_cases


def percentage(value: float | None) -> str:
    return "n/a" if value is None else f"{value * 100:.1f}%"


def main() -> None:
    cases = load_cases("benchmarks/cases.json")
    report = evaluate_cases(cases, keyword_baseline)
    summary = report["summary"]

    print("GWAS MCP agent benchmark — keyword baseline")
    print(f"Cases: {summary['total_cases']}")
    print(
        "Tool-selection accuracy: "
        f"{percentage(summary['tool_selection_accuracy'])}"
    )
    print(
        "Mean argument accuracy: "
        f"{percentage(summary['mean_argument_accuracy'])}"
    )
    print(
        "Exact task-success rate: "
        f"{percentage(summary['exact_task_success_rate'])}"
    )
    print(
        "Abstention accuracy: "
        f"{percentage(summary['abstention_accuracy'])}"
    )

    failures = [
        result for result in report["cases"] if not result["grade"]["task_success"]
    ]
    print(f"\nFailures ({len(failures)}):")
    for failure in failures:
        print(f"  - {failure['id']}: {failure['prediction']}")


if __name__ == "__main__":
    main()
