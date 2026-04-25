from __future__ import annotations

import asyncio
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from terra_cost.app import estimate, scan
from terra_cost.config import settings

app = typer.Typer(help="Estimate infrastructure cost from Terraform projects.")
console = Console()


@app.command("scan")
def scan_command(root: Path = Path.cwd()) -> None:
    resources = scan(root)
    table = Table(title=f"Terraform resources in {root}")
    table.add_column("Provider")
    table.add_column("Type")
    table.add_column("Name")
    table.add_column("File")

    for resource in resources:
        table.add_row(resource.provider, resource.resource_type, resource.name, str(resource.file_path))

    console.print(table)
    console.print(f"Found {len(resources)} resource(s).")


@app.command("estimate")
def estimate_command(root: Path = Path.cwd()) -> None:
    report = asyncio.run(estimate(root))
    table = Table(title=f"Estimated monthly cost for {root}")
    table.add_column("Resource")
    table.add_column("Monthly")
    table.add_column("Confidence")
    table.add_column("Supported")
    table.add_column("Assumptions")

    for line in report.lines:
        table.add_row(
            line.resource.identifier,
            f"{line.monthly_cost:.2f}",
            line.confidence,
            "yes" if line.supported else "no",
            "; ".join(line.assumptions) or "-",
        )

    console.print(table)
    console.print(f"Total monthly cost: {report.total_monthly_cost:.2f} {settings.currency}")
    console.print(f"Unsupported resources: {len(report.unsupported_resources)}")


if __name__ == "__main__":
    app()