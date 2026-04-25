from __future__ import annotations

from terra_cost.ai.openai_client import OpenAIInferenceService
from terra_cost.docs.research import DocumentationResearchService
from terra_cost.models import EstimateLine, TerraformResource
from terra_cost.pricing.base import PricingProvider, UnsupportedPricingProvider


class SeededReferencePricingProvider(PricingProvider):
    def __init__(self, cloud: str, inference: OpenAIInferenceService | None = None) -> None:
        self.cloud = cloud
        self._fallback = UnsupportedPricingProvider(inference=inference)

    async def estimate(
        self,
        resource: TerraformResource,
        docs: DocumentationResearchService,
    ) -> EstimateLine:
        line = await self._fallback.estimate(resource, docs)
        line.assumptions.insert(0, f"{self.cloud.upper()} pricing adapter is scaffolded but not implemented yet.")
        return line


def build_provider_registry(inference: OpenAIInferenceService | None = None) -> dict[str, PricingProvider]:
    return {
        "aws": SeededReferencePricingProvider("aws", inference=inference),
        "azurerm": SeededReferencePricingProvider("azure", inference=inference),
        "google": SeededReferencePricingProvider("gcp", inference=inference),
    }