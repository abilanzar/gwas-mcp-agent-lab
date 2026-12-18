"""Execute baseline predictions through MCP and grade returned outcomes."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from baseline_agent import keyword_baseline
from evaluation import load_cases
from outcome_evaluation import evaluate_outcomes


PROJECT_DIR = Path(__file__).parent


def percentage(value: float) -> str:
    return f"{value * 100:.1f}%"


async def main() -> None:
    cases = load_cases(PROJECT_DIR / "benchmarks" / "cases.json")
    parameters = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
        cwd=str(PROJECT_DIR),
    )

    async with stdio_client(parameters) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            report = await evaluate_outcomes(cases, keyword_baseline, session)

    summary = report["summary"]
    print("GWAS MCP outcome benchmark — keyword baseline")
    print(f"Cases: {summary['total_cases']}")
    print(f"Attempted tool calls: {summary['attempted_tool_calls']}")
    print(
        "Tool-execution success: "
        f"{percentage(summary['tool_execution_success_rate'])}"
    )
    print(f"Outcome accuracy: {percentage(summary['outcome_accuracy'])}")
    print(
        "End-to-end success: "
        f"{percentage(summary['end_to_end_success_rate'])}"
    )

    failures = [
        result for result in report["cases"] if not result["end_to_end_success"]
    ]
    print(f"\nEnd-to-end failures ({len(failures)}):")
    for failure in failures:
        print(
            f"  - {failure['id']}: prediction={failure['prediction']}; "
            f"execution_error={failure['execution_error']}"
        )


if __name__ == "__main__":
    asyncio.run(main())
