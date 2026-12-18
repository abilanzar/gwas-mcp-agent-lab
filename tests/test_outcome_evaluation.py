import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from baseline_agent import keyword_baseline
from evaluation import load_cases
from outcome_evaluation import evaluate_outcomes, outcome_matches


PROJECT_DIR = Path(__file__).parents[1]


def test_expected_nested_outcome_matches_richer_tool_result():
    expected = {
        "found": True,
        "variant": {"rsid": "rs12345"},
    }
    actual = {
        "found": True,
        "variant": {
            "rsid": "rs12345",
            "chromosome": "1",
            "position": 123456,
        },
        "source": "synthetic teaching dataset",
    }

    assert outcome_matches(expected, actual) is True
    assert outcome_matches(
        expected, {**actual, "variant": {"rsid": "rs67890"}}
    ) is False


@pytest.mark.anyio
async def test_outcome_evaluator_executes_real_mcp_call():
    cases = [
        {
            "id": "lookup",
            "prompt": "Look up rs12345.",
            "expected": {
                "tool": "lookup_variant",
                "arguments": {"rsid": "rs12345"},
            },
            "expected_outcome": {
                "found": True,
                "variant": {"rsid": "rs12345"},
            },
        },
        {
            "id": "abstain",
            "prompt": "Write a poem.",
            "expected": {"tool": None, "arguments": {}},
            "expected_outcome": None,
        },
    ]
    parameters = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
        cwd=str(PROJECT_DIR),
    )

    async with stdio_client(parameters) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            report = await evaluate_outcomes(cases, keyword_baseline, session)

    assert report["summary"] == {
        "total_cases": 2,
        "attempted_tool_calls": 1,
        "tool_execution_success_rate": 1.0,
        "outcome_accuracy": 1.0,
        "end_to_end_success_rate": 1.0,
    }


@pytest.mark.anyio
async def test_full_benchmark_grades_real_mcp_outcomes():
    cases = load_cases("benchmarks/cases.json")
    parameters = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
        cwd=str(PROJECT_DIR),
    )

    async with stdio_client(parameters) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            report = await evaluate_outcomes(cases, keyword_baseline, session)

    assert report["summary"] == {
        "total_cases": 12,
        "attempted_tool_calls": 8,
        "tool_execution_success_rate": 1.0,
        "outcome_accuracy": 8 / 9,
        "end_to_end_success_rate": 11 / 12,
    }
