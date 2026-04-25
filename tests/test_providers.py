from decimal import Decimal
from pathlib import Path

import pytest

from terra_cost.ai.openai_client import OpenAIInferenceService
from terra_cost.config import Settings
from terra_cost.docs.research import DocumentationResearchService
from terra_cost.models import PricingReference, TerraformResource
from terra_cost.pricing.catalogs import CatalogPrice
from terra_cost.pricing.providers import AWSPricingProvider, AzurePricingProvider


class StubAWSClient:
    async def ec2_ondemand_hourly(self, *, instance_type: str, region_code: str) -> CatalogPrice | None:
        assert instance_type == "t3.micro"
        assert region_code == "us-east-1"
        return CatalogPrice(
            unit_price=Decimal("0.0104"),
            unit="Hrs",
            description="Linux/UNIX usage",
            reference=PricingReference(provider="aws", title="AWS AmazonEC2 offer file", url="https://example.com/aws"),
        )


class StubAzureClient:
    async def vm_hourly(self, *, arm_sku_name: str, arm_region_name: str, is_windows: bool) -> CatalogPrice | None:
        assert arm_sku_name == "Standard_B1ms"
        assert arm_region_name == "eastus"
        assert is_windows is False
        return CatalogPrice(
            unit_price=Decimal("0.0207"),
            unit="1 Hour",
            description="Virtual Machines BS Series",
            reference=PricingReference(provider="azure", title="Azure Retail Prices API", url="https://example.com/azure"),
        )


@pytest.mark.asyncio
async def test_aws_provider_estimates_monthly_cost() -> None:
    provider = AWSPricingProvider(StubAWSClient(), inference=None)
    docs = DocumentationResearchService()
    resource = TerraformResource(
        provider="aws",
        resource_type="aws_instance",
        name="app",
        file_path=Path("main.tf"),
        values={"instance_type": "t3.micro", "availability_zone": "us-east-1a"},
        provider_config={"region": "us-east-1"},
    )

    line = await provider.estimate(resource, docs)

    assert line.supported is True
    assert line.monthly_cost == 7.59
    assert line.assumptions == []


@pytest.mark.asyncio
async def test_azure_provider_estimates_monthly_cost() -> None:
    provider = AzurePricingProvider(StubAzureClient(), inference=None)
    docs = DocumentationResearchService()
    resource = TerraformResource(
        provider="azurerm",
        resource_type="azurerm_linux_virtual_machine",
        name="app",
        file_path=Path("main.tf"),
        values={"size": "Standard_B1ms", "location": "eastus"},
    )

    line = await provider.estimate(resource, docs)

    assert line.supported is True
    assert line.monthly_cost == 15.11


def test_openai_service_returns_no_assumptions_without_key() -> None:
    service = OpenAIInferenceService(Settings(OPENAI_API_KEY=None, TERRA_COST_ENABLE_AI=False))

    assumptions = service.suggest_assumptions("aws_instance", missing_fields=["region"])

    assert assumptions == []