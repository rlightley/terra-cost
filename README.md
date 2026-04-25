# terra-cost

`terra-cost` is a Python CLI for estimating infrastructure costs from a Terraform project.

The scaffold focuses on the pieces that matter for a credible estimator:

- recursive Terraform discovery from the current working directory
- HCL parsing and normalized resource extraction
- pluggable pricing providers for AWS, Azure, and GCP
- OpenAI-assisted assumption inference for ambiguous Terraform inputs
- documentation-backed pricing research hooks for cloud catalog lookups

## Why Python

Python is the better starting point here because it gives us mature HCL parsing, fast iteration for provider-specific pricing adapters, and straightforward OpenAI integration without adding a compile step.

## Planned estimation flow

1. Scan the full directory tree for Terraform files.
2. Parse resources, data sources, variables, locals, and modules.
3. Normalize each resource into a provider-specific pricing query.
4. Resolve price data from official catalog APIs where available.
5. Use OpenAI only for ambiguity reduction, not as the source of truth for prices.
6. Attach assumptions, unsupported resources, and documentation references to the report.

## Cloud pricing sources

- AWS: Price List Bulk API and offer index published from `pricing.us-east-1.amazonaws.com`.
- Azure: Retail Prices API at `https://prices.azure.com/api/retail/prices`.
- GCP: Cloud Billing Catalog via `cloudbilling.googleapis.com`, especially `services.list` and `services.skus.list`.

## MCP and documentation research

The runtime package includes a documentation research layer so we can enrich estimates with primary-source references. In this scaffold, that layer is represented as a service boundary with seeded official pricing docs. If you later expose MCP-backed documentation tools to the app, that boundary is where they should attach.

The pricing layer already includes explicit seeded providers for AWS, AzureRM, and Google resources. They currently return documentation references and assumption scaffolding, which keeps the estimator honest while the catalog-specific pricing logic is implemented.

## Quick start

```bash
uv sync
cp .env.example .env
uv run terra-cost scan
```

## Commands

- `uv run terra-cost scan`: parse Terraform files and print discovered resources.
- `uv run terra-cost estimate`: run the scaffolded estimation pipeline and print a report.

## Current status

This is a scaffold, not a finished estimator. The CLI is runnable, the project structure is in place, and the next implementation steps are clear:

1. add provider-specific resource mappers
2. implement official pricing catalog clients
3. evaluate Terraform expressions and module inputs
4. use OpenAI to explain and narrow assumptions when inputs are incomplete

## Development

```bash
uv sync --extra dev
uv run pytest
uv run ruff check .
```