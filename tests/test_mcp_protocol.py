import json
import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PROJECT_DIR = Path(__file__).parents[1]


@pytest.mark.anyio
async def test_client_can_discover_and_call_tools():
    parameters = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
        cwd=str(PROJECT_DIR),
    )

    async with stdio_client(parameters) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            listed = await session.list_tools()
            assert {tool.name for tool in listed.tools} == {
                "lookup_variant",
                "validate_gwas_csv",
                "validate_gwas_row",
            }
            qc_tool = next(
                tool for tool in listed.tools if tool.name == "validate_gwas_row"
            )
            assert "genome_build" in qc_tool.inputSchema["required"]

            result = await session.call_tool(
                "lookup_variant", {"rsid": "rs12345"}
            )
            assert result.isError is False
            payload = json.loads(result.content[0].text)
            assert payload["found"] is True

            missing_build = await session.call_tool(
                "validate_gwas_row",
                {
                    "effect_allele": "A",
                    "other_allele": "G",
                    "beta": 0.12,
                    "p_value": 1e-6,
                    "sample_size": 10_000,
                },
            )
            assert missing_build.isError is True

            batch = await session.call_tool(
                "validate_gwas_csv", {"filename": "gwas_mixed.csv"}
            )
            assert batch.isError is False
            batch_payload = json.loads(batch.content[0].text)
            assert batch_payload["summary"]["invalid_rows"] == 2
