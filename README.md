# terra-cost

`terra-cost` is a Python CLI for estimating infrastructure costs from a Terraform project.

The scaffold focuses on the pieces that matter for a credible estimator:

- recursive Terraform discovery from the current working directory
- HCL parsing and normalized resource extraction
- pluggable pricing providers for AWS and Azure
- OpenAI-assisted assumption inference for ambiguous Terraform inputs
- documentation-backed pricing research hooks for cloud catalog lookups

## Why Python

Python is the better starting point here because it gives us mature HCL parsing, fast iteration for provider-specific pricing adapters, and straightforward OpenAI integration without adding a compile step.

## Planned estimation flow

1. Scan the full directory tree for Terraform files.
2. Parse resources, data sources, variables, locals, and modules.
3. Evaluate Terraform variables, locals, and local module inputs before pricing.
4. Normalize each resolved resource into a provider-specific pricing query.
5. Resolve price data from official AWS and Azure catalog APIs.
6. Use OpenAI only for ambiguity reduction, not as the source of truth for prices.
7. Attach assumptions, unsupported resources, and documentation references to the report.

## Cloud pricing sources

- AWS: Price List Bulk API and offer index published from `pricing.us-east-1.amazonaws.com`.
- Azure: Retail Prices API at `https://prices.azure.com/api/retail/prices`.

## MCP and documentation research

The runtime package includes a documentation research layer so we can enrich estimates with primary-source references. In this scaffold, that layer is represented as a service boundary with seeded official pricing docs. If you later expose MCP-backed documentation tools to the app, that boundary is where they should attach.

The pricing layer now uses official AWS and Azure catalog clients. The current resource support is intentionally narrow and explicit:

- AWS EC2 on-demand Linux instances via `aws_instance`
- Azure Linux and Windows virtual machines via `azurerm_linux_virtual_machine` and `azurerm_windows_virtual_machine`

Unsupported resources still appear in the report with references and assumptions instead of fabricated prices.

## Quick start

```bash
uv sync
cp .env.example .env
uv run terra-cost scan
```

## Commands

- `uv run terra-cost scan`: parse Terraform files and print discovered resources.
- `uv run terra-cost estimate`: run the estimation pipeline and print a report.

## Current status

This is still an early estimator, but the core pricing path is live for AWS and Azure virtual machines. Terraform variables, locals, provider configuration, and local module inputs are resolved before the pricing adapters run.

Current limitations:

1. remote modules are not evaluated yet
2. only local module sources are supported
3. non-VM resources still fall back to unsupported entries
4. OpenAI is used only to generate assumption text when pricing inputs are missing or ambiguous

## Development

```bash
uv sync --extra dev
uv run pytest
uv run ruff check .
```
