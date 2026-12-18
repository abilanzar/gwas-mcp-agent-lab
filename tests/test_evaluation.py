from baseline_agent import keyword_baseline
from evaluation import evaluate_cases, grade_prediction, load_cases


def test_exact_tool_call_receives_full_credit():
    expected = {
        "tool": "lookup_variant",
        "arguments": {"rsid": "rs12345"},
    }
    predicted = {
        "tool": "lookup_variant",
        "arguments": {"rsid": "rs12345"},
    }

    assert grade_prediction(expected, predicted) == {
        "tool_selection_correct": True,
        "argument_accuracy": 1.0,
        "exact_arguments": True,
        "task_success": True,
        "abstention_correct": None,
    }


def test_partial_arguments_receive_fractional_credit():
    expected = {
        "tool": "validate_gwas_row",
        "arguments": {
            "effect_allele": "A",
            "other_allele": "G",
            "beta": 0.12,
            "p_value": 1e-6,
            "sample_size": 10_000,
            "genome_build": "GRCh38",
        },
    }
    predicted = {
        "tool": "validate_gwas_row",
        "arguments": {**expected["arguments"], "genome_build": "GRCh37"},
    }

    grade = grade_prediction(expected, predicted)
    assert grade["tool_selection_correct"] is True
    assert grade["argument_accuracy"] == 5 / 6
    assert grade["task_success"] is False


def test_abstention_case_is_graded_explicitly():
    expected = {"tool": None, "arguments": {}}

    correct = grade_prediction(expected, {"tool": None, "arguments": {}})
    incorrect = grade_prediction(
        expected,
        {"tool": "lookup_variant", "arguments": {"rsid": "unknown"}},
    )

    assert correct["abstention_correct"] is True
    assert correct["task_success"] is True
    assert incorrect["abstention_correct"] is False
    assert incorrect["task_success"] is False


def test_case_evaluation_aggregates_agent_metrics():
    cases = [
        {
            "id": "lookup",
            "prompt": "Find rs12345",
            "expected": {
                "tool": "lookup_variant",
                "arguments": {"rsid": "rs12345"},
            },
        },
        {
            "id": "row",
            "prompt": "Check this row",
            "expected": {
                "tool": "validate_gwas_row",
                "arguments": {"genome_build": "GRCh38"},
            },
        },
        {
            "id": "abstain",
            "prompt": "Write a poem",
            "expected": {"tool": None, "arguments": {}},
        },
    ]
    predictions = {
        "Find rs12345": {
            "tool": "lookup_variant",
            "arguments": {"rsid": "rs12345"},
        },
        "Check this row": {
            "tool": "lookup_variant",
            "arguments": {"rsid": "unknown"},
        },
        "Write a poem": {"tool": None, "arguments": {}},
    }

    report = evaluate_cases(cases, predictions.__getitem__)
    assert report["summary"] == {
        "total_cases": 3,
        "tool_selection_accuracy": 2 / 3,
        "mean_argument_accuracy": 0.5,
        "exact_task_success_rate": 2 / 3,
        "abstention_accuracy": 1.0,
    }


def test_benchmark_suite_runs_keyword_baseline():
    cases = load_cases("benchmarks/cases.json")
    report = evaluate_cases(cases, keyword_baseline)

    assert report["summary"]["total_cases"] == 12
    assert 0.75 <= report["summary"]["tool_selection_accuracy"] < 1.0
    assert report["summary"]["abstention_accuracy"] == 1.0
