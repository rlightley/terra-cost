from __future__ import annotations

from abc import ABC, abstractmethod

from terra_cost.ai.openai_client import OpenAIInferenceService
from terra_cost.docs.research import DocumentationResearchService
from terra_cost.models import EstimateLine, TerraformResource


class PricingProvider(ABC):
    cloud: str

    @abstractmethod
    async def estimate(
        self,
        resource: TerraformResource,
        docs: DocumentationResearchService,
    ) -> EstimateLine:
        raise NotImplementedError


class UnsupportedPricingProvider(PricingProvider):
    cloud = "unsupported"

    async def estimate(
        self,
        resource: TerraformResource,
        docs: DocumentationResearchService,
    ) -> EstimateLine:
        return EstimateLine(
            resource=resource,
            assumptions=["No pricing adapter is registered for this resource yet."],
            references=docs.default_references(resource.provider),
            supported=False,
        )