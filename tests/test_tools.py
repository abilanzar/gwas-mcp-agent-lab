from gwas_tools import lookup_variant, validate_gwas_row


def test_lookup_known_variant():
    result = lookup_variant("RS12345")
    assert result["found"] is True
    assert result["variant"]["position"] == 123456


def test_lookup_rejects_invalid_identifier():
    result = lookup_variant("12345")
    assert result["found"] is False
    assert "start with" in result["error"]


def test_valid_gwas_row():
    result = validate_gwas_row("a", "g", 0.12, 1e-6, 10_000, "GRCh37")
    assert result["valid"] is True
    assert result["normalized"]["effect_allele"] == "A"
    assert result["normalized"]["genome_build"] == "GRCh37"


def test_gwas_row_normalizes_lowercase_grch38():
    result = validate_gwas_row("C", "T", -0.08, 0.002, 5_000, "grch38")
    assert result["valid"] is True
    assert result["normalized"]["genome_build"] == "GRCh38"


def test_gwas_row_rejects_unknown_genome_build():
    result = validate_gwas_row("A", "G", 0.12, 1e-6, 10_000, "hg19")
    assert result["valid"] is False
    assert "genome_build must be GRCh37 or GRCh38" in result["issues"]


def test_invalid_gwas_row_reports_all_detected_problems():
    result = validate_gwas_row("A", "A", float("inf"), 1.2, 0, "GRCh37")
    assert result["valid"] is False
    assert len(result["issues"]) == 4
