"""Start the local MCP server and make two example tool calls."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


PROJECT_DIR = Path(__file__).parent


def text_payload(result) -> dict:
    """Decode the JSON text returned by the teaching server."""
    return json.loads(result.content[0].text)


async def main() -> None:
    server = StdioServerParameters(
        command=sys.executable,
        args=["server.py"],
        cwd=str(PROJECT_DIR),
    )

    async with stdio_client(server) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()

            available = await session.list_tools()
            print("Tools discovered by the MCP client:")
            for tool in available.tools:
                print(f"  - {tool.name}: {tool.description}")

            lookup = await session.call_tool(
                "lookup_variant", {"rsid": "rs12345"}
            )
            print("\nResult from lookup_variant:")
            print(json.dumps(text_payload(lookup), indent=2))

            qc = await session.call_tool(
                "validate_gwas_row",
                {
                    "effect_allele": "A",
                    "other_allele": "A",
                    "beta": 0.12,
                    "p_value": 1.2,
                    "sample_size": 0,
                    "genome_build": "grch38",
                },
            )
            print("\nResult from validate_gwas_row:")
            print(json.dumps(text_payload(qc), indent=2))

            batch = await session.call_tool(
                "validate_gwas_csv", {"filename": "gwas_mixed.csv"}
            )
            batch_payload = text_payload(batch)
            print("\nSummary from validate_gwas_csv:")
            print(json.dumps(batch_payload["summary"], indent=2))
            print("Invalid rows:")
            for row in batch_payload["rows"]:
                if not row["valid"]:
                    print(
                        f"  - CSV row {row['row_number']} ({row['rsid']}): "
                        f"{'; '.join(row['issues'])}"
                    )


if __name__ == "__main__":
    asyncio.run(main())
