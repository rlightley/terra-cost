from __future__ import annotations

from decimal import Decimal

from terra_cost.ai.openai_client import OpenAIInferenceService
from terra_cost.docs.research import DocumentationResearchService
from terra_cost.models import EstimateLine, TerraformResource
from terra_cost.pricing.base import PricingProvider, UnsupportedPricingProvider
from terra_cost.pricing.catalogs import AWSPriceListClient, AzureRetailPricesClient, CatalogPrice


HOURS_PER_MONTH = Decimal("730")


def _estimate_line(
    resource: TerraformResource,
    quote: CatalogPrice,
    *,
    docs: DocumentationResearchService,
    confidence: str = "high",
    assumptions: list[str] | None = None,
) -> EstimateLine:
    references = docs.default_references(resource.provider)
    references.append(quote.reference)
    monthly_cost = float((quote.unit_price * HOURS_PER_MONTH).quantize(Decimal("0.01")))
    return EstimateLine(
        resource=resource,
        monthly_cost=monthly_cost,
        confidence=confidence,
        assumptions=assumptions or [],
        references=references,
        supported=True,
    )


class AWSPricingProvider(PricingProvider):
    cloud = "aws"

    def __init__(self, catalog: AWSPriceListClient, inference: OpenAIInferenceService | None = None) -> None:
        self._catalog = catalog
        self._inference = inference
        self._fallback = UnsupportedPricingProvider()

    async def estimate(
        self,
        resource: TerraformResource,
        docs: DocumentationResearchService,
    ) -> EstimateLine:
        if resource.resource_type != "aws_instance":
            return await self._fallback.estimate(resource, docs)

        instance_type = resource.values.get("instance_type")
        region = _aws_region(resource)
        missing = [name for name, value in {"instance_type": instance_type, "region": region}.items() if not value]
        if missing:
            assumptions = [f"Missing required AWS pricing input: {field}." for field in missing]
            assumptions.extend(_ai_assumptions(self._inference, resource, missing_fields=missing))
            return EstimateLine(
                resource=resource,
                confidence="low",
                assumptions=assumptions,
                references=docs.default_references(resource.provider),
                supported=False,
            )

        quote = await self._catalog.ec2_ondemand_hourly(instance_type=instance_type, region_code=region)
        if quote is None:
            ambiguity = [f"No AWS on-demand EC2 price matched {instance_type} in {region}."]
            assumptions = ambiguity + _ai_assumptions(self._inference, resource, ambiguity_notes=ambiguity)
            return EstimateLine(
                resource=resource,
                confidence="low",
                assumptions=assumptions,
                references=docs.default_references(resource.provider),
                supported=False,
            )

        return _estimate_line(resource, quote, docs=docs)


class AzurePricingProvider(PricingProvider):
    cloud = "azure"

    def __init__(self, catalog: AzureRetailPricesClient, inference: OpenAIInferenceService | None = None) -> None:
        self._catalog = catalog
        self._inference = inference
        self._fallback = UnsupportedPricingProvider()

    async def estimate(
        self,
        resource: TerraformResource,
        docs: DocumentationResearchService,
    ) -> EstimateLine:
        if resource.resource_type not in {"azurerm_linux_virtual_machine", "azurerm_windows_virtual_machine"}:
            return await self._fallback.estimate(resource, docs)

        size = resource.values.get("size") or resource.values.get("vm_size")
        region = resource.values.get("location") or resource.provider_config.get("location")
        missing = [name for name, value in {"size": size, "location": region}.items() if not value]
        if missing:
            assumptions = [f"Missing required Azure pricing input: {field}." for field in missing]
            assumptions.extend(_ai_assumptions(self._inference, resource, missing_fields=missing))
            return EstimateLine(
                resource=resource,
                confidence="low",
                assumptions=assumptions,
                references=docs.default_references(resource.provider),
                supported=False,
            )

        quote = await self._catalog.vm_hourly(
            arm_sku_name=size,
            arm_region_name=region,
            is_windows=resource.resource_type == "azurerm_windows_virtual_machine",
        )
        if quote is None:
            ambiguity = [f"No Azure VM retail price matched {size} in {region}."]
            assumptions = ambiguity + _ai_assumptions(self._inference, resource, ambiguity_notes=ambiguity)
            return EstimateLine(
                resource=resource,
                confidence="low",
                assumptions=assumptions,
                references=docs.default_references(resource.provider),
                supported=False,
            )

        return _estimate_line(resource, quote, docs=docs)


def _aws_region(resource: TerraformResource) -> str | None:
    availability_zone = resource.values.get("availability_zone")
    if isinstance(availability_zone, str) and len(availability_zone) > 1:
        return availability_zone[:-1]
    return resource.provider_config.get("region") or resource.values.get("region")


def _ai_assumptions(
    inference: OpenAIInferenceService | None,
    resource: TerraformResource,
    *,
    missing_fields: list[str] | None = None,
    ambiguity_notes: list[str] | None = None,
) -> list[str]:
    if inference is None:
        return []
    return inference.suggest_assumptions(
        resource.resource_type,
        missing_fields=missing_fields,
        ambiguity_notes=ambiguity_notes,
    )

def build_provider_registry(
    inference: OpenAIInferenceService | None = None,
    *,
    aws_catalog: AWSPriceListClient | None = None,
    azure_catalog: AzureRetailPricesClient | None = None,
) -> dict[str, PricingProvider]:
    return {
        "aws": AWSPricingProvider(aws_catalog or AWSPriceListClient(), inference=inference),
        "azurerm": AzurePricingProvider(azure_catalog or AzureRetailPricesClient(), inference=inference),
    }