from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field


class TerraformResource(BaseModel):
    provider: str
    resource_type: str
    name: str
    file_path: Path
    values: dict[str, Any] = Field(default_factory=dict)
    provider_config: dict[str, Any] = Field(default_factory=dict)

    @property
    def identifier(self) -> str:
        return f"{self.resource_type}.{self.name}"


class PricingReference(BaseModel):
    provider: str
    title: str
    url: str


class EstimateLine(BaseModel):
    resource: TerraformResource
    monthly_cost: float = 0.0
    confidence: Literal["high", "medium", "low"] = "low"
    assumptions: list[str] = Field(default_factory=list)
    references: list[PricingReference] = Field(default_factory=list)
    supported: bool = False


class TerraformScanResult(BaseModel):
    resources: list[TerraformResource] = Field(default_factory=list)


class EstimateReport(BaseModel):
    root_path: Path
    resources: list[TerraformResource] = Field(default_factory=list)
    lines: list[EstimateLine] = Field(default_factory=list)

    @property
    def total_monthly_cost(self) -> float:
        return round(sum(line.monthly_cost for line in self.lines), 2)

    @property
    def unsupported_resources(self) -> list[TerraformResource]:
        return [line.resource for line in self.lines if not line.supported]