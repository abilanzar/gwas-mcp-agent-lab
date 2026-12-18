"""MCP server exposing small, read-only GWAS teaching tools."""

from mcp.server.fastmcp import FastMCP

from gwas_tools import lookup_variant as lookup_variant_core
from gwas_tools import validate_gwas_csv as validate_gwas_csv_core
from gwas_tools import validate_gwas_row as validate_gwas_row_core


mcp = FastMCP("GWAS learning tools")


@mcp.tool()
def lookup_variant(rsid: str) -> dict:
    """Look up an rsID in a small synthetic teaching dataset."""
    return lookup_variant_core(rsid)


@mcp.tool()
def validate_gwas_row(
    effect_allele: str,
    other_allele: str,
    beta: float,
    p_value: float,
    sample_size: int,
    genome_build: str,
) -> dict:
    """Check alleles, beta, P value, sample size, and genome build for one row."""
    return validate_gwas_row_core(
        effect_allele=effect_allele,
        other_allele=other_allele,
        beta=beta,
        p_value=p_value,
        sample_size=sample_size,
        genome_build=genome_build,
    )


@mcp.tool()
def validate_gwas_csv(filename: str) -> dict:
    """Validate every row in a teaching CSV and return a batch QC summary."""
    return validate_gwas_csv_core(filename)


if __name__ == "__main__":
    mcp.run(transport="stdio")
