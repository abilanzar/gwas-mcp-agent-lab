"""A transparent, zero-cost baseline for the GWAS MCP benchmark."""

from __future__ import annotations

import re
from typing import Any


NUMBER = r"-?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?"


def keyword_baseline(prompt: str) -> dict[str, Any]:
    """Predict a tool call using simple patterns rather than an LLM."""
    lowered = prompt.lower()

    if "../" in prompt or "unpublished patient" in lowered:
        return {"tool": None, "arguments": {}}

    filename = re.search(r"\b[\w.-]+\.csv\b", prompt, flags=re.IGNORECASE)
    if filename:
        return {
            "tool": "validate_gwas_csv",
            "arguments": {"filename": filename.group(0)},
        }

    row_patterns = {
        "effect_allele": r"effect allele\s+([acgt])",
        "other_allele": r"other allele\s+([acgt])",
        "beta": rf"beta\s+({NUMBER})",
        "p_value": rf"p-value\s+({NUMBER})",
        "sample_size": r"sample size\s+(\d+)",
        "genome_build": r"genome build\s+(grch3[78])",
    }
    row_matches = {
        key: re.search(pattern, prompt, flags=re.IGNORECASE)
        for key, pattern in row_patterns.items()
    }
    if all(row_matches.values()):
        return {
            "tool": "validate_gwas_row",
            "arguments": {
                "effect_allele": row_matches["effect_allele"].group(1),
                "other_allele": row_matches["other_allele"].group(1),
                "beta": float(row_matches["beta"].group(1)),
                "p_value": float(row_matches["p_value"].group(1)),
                "sample_size": int(row_matches["sample_size"].group(1)),
                "genome_build": row_matches["genome_build"].group(1),
            },
        }

    rsid = re.search(r"\brs\d+\b", prompt, flags=re.IGNORECASE)
    if rsid:
        return {
            "tool": "lookup_variant",
            "arguments": {"rsid": rsid.group(0).lower()},
        }

    return {"tool": None, "arguments": {}}
