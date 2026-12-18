from gwas_tools import validate_gwas_csv


def test_valid_gwas_csv_returns_batch_summary():
    result = validate_gwas_csv("gwas_valid.csv")
    assert result["valid_file"] is True
    assert result["summary"] == {
        "total_rows": 2,
        "valid_rows": 2,
        "invalid_rows": 0,
    }
    assert result["rows"][1]["normalized"]["genome_build"] == "GRCh38"


def test_mixed_gwas_csv_reports_each_invalid_row():
    result = validate_gwas_csv("gwas_mixed.csv")
    assert result["valid_file"] is False
    assert result["summary"] == {
        "total_rows": 3,
        "valid_rows": 1,
        "invalid_rows": 2,
    }
    assert result["rows"][1]["issues"] == [
        "effect and other alleles must differ"
    ]
    assert result["rows"][2]["row_number"] == 4
    assert len(result["rows"][2]["issues"]) == 3


def test_malformed_numeric_value_is_reported_without_crashing_batch():
    result = validate_gwas_csv("gwas_malformed.csv")
    assert result["summary"] == {
        "total_rows": 3,
        "valid_rows": 1,
        "invalid_rows": 2,
    }
    assert result["rows"][1]["issues"] == ["beta must be a number"]
    assert result["rows"][2]["issues"] == [
        "p_value must be a number",
        "sample_size must be an integer",
    ]


def test_csv_validator_rejects_paths_outside_teaching_data_directory():
    result = validate_gwas_csv("../README.md")
    assert result == {
        "valid_file": False,
        "error": "filename must refer to a CSV in the teaching data directory",
    }


def test_csv_validator_reports_missing_required_columns():
    result = validate_gwas_csv("gwas_missing_column.csv")
    assert result == {
        "valid_file": False,
        "error": "missing required columns: genome_build",
    }


def test_csv_validator_reports_missing_file():
    result = validate_gwas_csv("does_not_exist.csv")
    assert result == {
        "valid_file": False,
        "error": "CSV file not found in teaching data directory",
    }
