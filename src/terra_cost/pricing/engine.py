from __future__ import annotations

from terra_cost.docs.research import DocumentationResearchService
from terra_cost.models import EstimateReport, TerraformResource
from terra_cost.pricing.base import PricingProvider, UnsupportedPricingProvider


class PricingEngine:
    def __init__(self, providers: dict[str, PricingProvider], docs: DocumentationResearchService) -> None:
        self._providers = providers
        self._docs = docs
        self._fallback = UnsupportedPricingProvider()

    async def estimate_resources(self, root_path, resources: list[TerraformResource]) -> EstimateReport:
        lines = []
        for resource in resources:
            provider = self._providers.get(resource.provider, self._fallback)
            lines.append(await provider.estimate(resource, self._docs))
        return EstimateReport(root_path=root_path, resources=resources, lines=lines)