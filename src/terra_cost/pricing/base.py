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

    def __init__(self, inference: OpenAIInferenceService | None = None) -> None:
        self._inference = inference

    async def estimate(
        self,
        resource: TerraformResource,
        docs: DocumentationResearchService,
    ) -> EstimateLine:
        assumptions = ["No pricing adapter is registered for this resource yet."]
        if self._inference is not None:
            assumptions.extend(self._inference.summarize_missing_inputs(resource.resource_type, resource.values))
        return EstimateLine(
            resource=resource,
            assumptions=assumptions,
            references=docs.default_references(resource.provider),
            supported=False,
        )