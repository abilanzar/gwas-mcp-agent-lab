"""Testable GWAS functions used by the MCP server.

The example dataset is synthetic and is not suitable for scientific analysis.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any


DATA_DIR = Path(__file__).parent / "data"
DATA_PATH = DATA_DIR / "variants.csv"
VALID_ALLELES = {"A", "C", "G", "T"}
CANONICAL_GENOME_BUILDS = {"grch37": "GRCh37", "grch38": "GRCh38"}
REQUIRED_GWAS_COLUMNS = (
    "effect_allele",
    "other_allele",
    "beta",
    "p_value",
    "sample_size",
    "genome_build",
)


def lookup_variant(rsid: str) -> dict[str, Any]:
    """Look up one synthetic variant by rsID."""
    normalized_rsid = rsid.strip().lower()
    if not normalized_rsid.startswith("rs"):
        return {"found": False, "error": "rsid must start with 'rs'"}

    with DATA_PATH.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["rsid"].lower() == normalized_rsid:
                return {
                    "found": True,
                    "variant": {
                        "rsid": row["rsid"],
                        "chromosome": row["chromosome"],
                        "position": int(row["position"]),
                        "effect_allele": row["effect_allele"],
                        "other_allele": row["other_allele"],
                        "beta": float(row["beta"]),
                        "p_value": float(row["p_value"]),
                        "trait": row["trait"],
                    },
                    "source": "synthetic teaching dataset",
                }

    return {"found": False, "error": f"{rsid} is not in the teaching dataset"}


def validate_gwas_row(
    effect_allele: str,
    other_allele: str,
    beta: float,
    p_value: float,
    sample_size: int,
    genome_build: str,
) -> dict[str, Any]:
    """Run basic, deterministic QC checks on one GWAS result row."""
    issues: list[str] = []
    effect = effect_allele.strip().upper()
    other = other_allele.strip().upper()
    build_input = genome_build.strip()
    build = CANONICAL_GENOME_BUILDS.get(build_input.lower(), build_input)

    if effect not in VALID_ALLELES or other not in VALID_ALLELES:
        issues.append("alleles must each be one of A, C, G, or T")
    if effect == other:
        issues.append("effect and other alleles must differ")
    if not math.isfinite(beta):
        issues.append("beta must be finite")
    if not math.isfinite(p_value) or not 0 <= p_value <= 1:
        issues.append("p_value must be between 0 and 1")
    if sample_size <= 0:
        issues.append("sample_size must be positive")
    if build not in CANONICAL_GENOME_BUILDS.values():
        issues.append("genome_build must be GRCh37 or GRCh38")

    return {
        "valid": not issues,
        "issues": issues,
        "normalized": {
            "effect_allele": effect,
            "other_allele": other,
            "beta": beta,
            "p_value": p_value,
            "sample_size": sample_size,
            "genome_build": build,
        },
    }


def validate_gwas_csv(filename: str) -> dict[str, Any]:
    """Validate all GWAS rows in a CSV from the synthetic data directory."""
    requested_path = Path(filename)
    if requested_path.name != filename or requested_path.suffix.lower() != ".csv":
        return {
            "valid_file": False,
            "error": "filename must refer to a CSV in the teaching data directory",
        }

    csv_path = DATA_DIR / requested_path
    if not csv_path.is_file():
        return {
            "valid_file": False,
            "error": "CSV file not found in teaching data directory",
        }

    rows: list[dict[str, Any]] = []

    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing_columns = [
            column
            for column in REQUIRED_GWAS_COLUMNS
            if column not in (reader.fieldnames or [])
        ]
        if missing_columns:
            return {
                "valid_file": False,
                "error": f"missing required columns: {', '.join(missing_columns)}",
            }

        for row_number, row in enumerate(reader, start=2):
            parsing_issues: list[str] = []
            try:
                beta = float(row["beta"])
            except ValueError:
                beta = 0.0
                parsing_issues.append("beta must be a number")
            try:
                p_value = float(row["p_value"])
            except ValueError:
                p_value = 0.0
                parsing_issues.append("p_value must be a number")
            try:
                sample_size = int(row["sample_size"])
            except ValueError:
                sample_size = 0
                parsing_issues.append("sample_size must be an integer")

            if parsing_issues:
                rows.append(
                    {
                        "row_number": row_number,
                        "rsid": row.get("rsid", ""),
                        "valid": False,
                        "issues": parsing_issues,
                        "normalized": dict(row),
                    }
                )
                continue

            result = validate_gwas_row(
                effect_allele=row["effect_allele"],
                other_allele=row["other_allele"],
                beta=beta,
                p_value=p_value,
                sample_size=sample_size,
                genome_build=row["genome_build"],
            )
            rows.append(
                {
                    "row_number": row_number,
                    "rsid": row.get("rsid", ""),
                    **result,
                }
            )

    valid_rows = sum(row["valid"] for row in rows)
    return {
        "valid_file": all(row["valid"] for row in rows),
        "filename": filename,
        "summary": {
            "total_rows": len(rows),
            "valid_rows": valid_rows,
            "invalid_rows": len(rows) - valid_rows,
        },
        "rows": rows,
    }
