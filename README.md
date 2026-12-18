# GWAS MCP Agent Lab

This project is a small Model Context Protocol (MCP) server and agent-evaluation
harness for learning how an AI application discovers, calls, and evaluates typed
GWAS tools. It uses synthetic data only.

## Mental model

```text
AI host (Claude, Codex, or another client)
              |
              | MCP messages
              v
      this Python server
              |
              +-- lookup_variant(...)
              +-- validate_gwas_row(...)
              +-- validate_gwas_csv(...)
```

The model does not execute these Python functions directly. The host asks the
server which tools exist, sends a validated tool request, and returns the tool
result to the model.

## Run the deterministic tests first

```bash
cd Career/Projects/MCP_GWAS_STARTER
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
pytest -q
```

## Start the MCP server

```bash
source .venv/bin/activate
python server.py
```

The server uses the `stdio` transport, so a compatible AI host normally starts
it as a subprocess. A blank-looking terminal is expected while it waits for MCP
messages. **Do not type or press Enter in that terminal:** standard input is the
protocol channel, so ordinary text or a blank line is invalid MCP JSON. Stop it
with `Ctrl-C`.

## See MCP working from end to end

Instead of starting the server by itself, run the included client demonstration:

```bash
source .venv/bin/activate
python demo_client.py
```

The client starts `server.py`, discovers its tools, calls all three tools, prints the
results, and shuts the server down. This is the easiest first demonstration of
the host/client/server relationship.

## Session 2: genome-build validation

`validate_gwas_row` requires a `genome_build` argument. Accepted values are
`GRCh37` and `GRCh38`; capitalization and surrounding whitespace are normalized
to those canonical labels. Other labels, including `hg19`, are rejected so the
result does not silently mix naming conventions.

Example MCP arguments:

```json
{
  "effect_allele": "A",
  "other_allele": "G",
  "beta": 0.12,
  "p_value": 0.000001,
  "sample_size": 10000,
  "genome_build": "GRCh38"
}
```

## Session 3: multi-row CSV validation

The `validate_gwas_csv` MCP tool validates every row in a CSV and returns row
numbers, issues, normalized values, and aggregate counts. For safety, it accepts
only a CSV filename located in this project's `data/` directory; absolute paths
and path traversal such as `../private.csv` are rejected.

Required columns are:

```text
effect_allele, other_allele, beta, p_value, sample_size, genome_build
```

An optional `rsid` column is included in row-level reports. Try the supplied
files with the demo client or change its filename to `gwas_valid.csv`,
`gwas_malformed.csv`, or `gwas_missing_column.csv`.

## Session 4: deterministic agent benchmark

The benchmark in `benchmarks/cases.json` contains 12 curated prompts covering
tool selection, argument extraction, paraphrase robustness, malformed-file
handling, safe abstention, and path-traversal safety. The deterministic grader
reports:

- tool-selection accuracy;
- mean per-argument accuracy;
- exact task-success rate;
- abstention accuracy;
- case-level failures for error analysis.

Run the zero-cost keyword baseline:

```bash
source .venv/bin/activate
python run_benchmark.py
```

This baseline is intentionally simple and misses at least one paraphrased case.
It establishes a reproducible comparison point for a future LLM agent without
using an API key or incurring model cost.

Baseline measured on December 17, 2026:

| Metric | Result |
| --- | ---: |
| Tool-selection accuracy | 91.7% |
| Mean argument accuracy (tool cases only) | 88.9% |
| Exact task-success rate | 91.7% |
| Abstention accuracy | 100.0% |

The single failure was `lookup_03`: the baseline did not understand the
paraphrase “reference SNP 11111.” This is an observed baseline limitation, not
an estimate.

## Session 5: MCP execution and outcome grading

Session 4 grades proposed tool calls. Session 5 goes further: it starts the real
MCP server, executes every predicted call, and compares the returned result with
the case's expected nested outcome. Run it with:

```bash
source .venv/bin/activate
python run_outcome_benchmark.py
```

Measured on December 17, 2026:

| Metric | Denominator | Result |
| --- | --- | ---: |
| Tool-execution success | 8 attempted calls | 100.0% |
| Outcome accuracy | 9 cases requiring tools | 88.9% |
| End-to-end success | all 12 cases | 91.7% |

Outcome accuracy counts the missed `lookup_03` call as incorrect even though no
tool was attempted. End-to-end success additionally gives credit for the three
cases where abstaining was the correct behavior. Expected outcomes are partial
nested specifications, so tools may return useful additional fields without
being penalized.

## What to inspect

1. `gwas_tools.py` contains ordinary, testable Python functions.
2. `server.py` uses `@mcp.tool()` to expose them through MCP.
3. Function type hints and docstrings become the tool schema and instructions.
4. `tests/test_tools.py` tests scientific logic without needing an LLM.
5. `tests/test_mcp_protocol.py` starts the server and proves that a real MCP
   client can discover and call its tools.

## Safe next exercises

1. Add a test for an absent rsID.
2. Expand the benchmark from 12 to at least 30 independently reviewed cases.
3. Add latency and trace recording for each executed tool call.
4. Compare the keyword baseline with one LLM agent under a capped API budget.

Do not connect unpublished or identifiable data until you understand the host's
data handling, logging, permissions, and retention behavior.
