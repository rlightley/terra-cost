from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import httpx

from terra_cost.models import PricingReference


AWS_PRICING_BASE_URL = "https://pricing.us-east-1.amazonaws.com"
AZURE_PRICING_BASE_URL = "https://prices.azure.com/api/retail/prices"


@dataclass
class CatalogPrice:
    unit_price: Decimal
    unit: str
    description: str
    reference: PricingReference


class AWSPriceListClient:
    def __init__(self, client: httpx.AsyncClient | None = None) -> None:
        self._client = client or httpx.AsyncClient(timeout=60)
        self._offer_index: dict[str, Any] | None = None
        self._offer_cache: dict[str, dict[str, Any]] = {}

    async def ec2_ondemand_hourly(self, *, instance_type: str, region_code: str) -> CatalogPrice | None:
        offer = await self._offer_file("AmazonEC2")
        for sku, product in offer.get("products", {}).items():
            attributes = product.get("attributes", {})
            if attributes.get("instanceType") != instance_type:
                continue
            if attributes.get("regionCode") != region_code:
                continue
            if attributes.get("operatingSystem") != "Linux":
                continue
            if attributes.get("tenancy") != "Shared":
                continue
            if attributes.get("preInstalledSw") != "NA":
                continue
            if attributes.get("capacitystatus") != "Used":
                continue

            term_map = offer.get("terms", {}).get("OnDemand", {}).get(sku, {})
            for term in term_map.values():
                for dimension in term.get("priceDimensions", {}).values():
                    usd_price = dimension.get("pricePerUnit", {}).get("USD")
                    if usd_price is None:
                        continue
                    return CatalogPrice(
                        unit_price=Decimal(usd_price),
                        unit=dimension.get("unit", "Hrs"),
                        description=dimension.get("description", "AWS EC2 On-Demand"),
                        reference=PricingReference(
                            provider="aws",
                            title="AWS AmazonEC2 offer file",
                            url=f"{AWS_PRICING_BASE_URL}/offers/v1.0/aws/AmazonEC2/current/index.json",
                        ),
                    )
        return None

    async def _offer_file(self, offer_code: str) -> dict[str, Any]:
        if offer_code in self._offer_cache:
            return self._offer_cache[offer_code]
        offer_index = await self._offer_index_file()
        offer_path = offer_index["offers"][offer_code]["currentVersionUrl"]
        data = await self._get_json(f"{AWS_PRICING_BASE_URL}{offer_path}")
        self._offer_cache[offer_code] = data
        return data

    async def _offer_index_file(self) -> dict[str, Any]:
        if self._offer_index is None:
            self._offer_index = await self._get_json(f"{AWS_PRICING_BASE_URL}/offers/v1.0/aws/index.json")
        return self._offer_index

    async def _get_json(self, url: str) -> dict[str, Any]:
        response = await self._client.get(url)
        response.raise_for_status()
        return response.json()


class AzureRetailPricesClient:
    def __init__(self, client: httpx.AsyncClient | None = None) -> None:
        self._client = client or httpx.AsyncClient(timeout=30)

    async def vm_hourly(
        self,
        *,
        arm_sku_name: str,
        arm_region_name: str,
        is_windows: bool,
    ) -> CatalogPrice | None:
        params = {
            "$filter": (
                f"serviceName eq 'Virtual Machines' and armRegionName eq '{arm_region_name}' "
                f"and armSkuName eq '{arm_sku_name}' and priceType eq 'Consumption'"
            )
        }
        response = await self._client.get(AZURE_PRICING_BASE_URL, params=params)
        response.raise_for_status()
        items = response.json().get("Items", [])

        filtered = []
        for item in items:
            product_name = item.get("productName", "")
            has_windows = "Windows" in product_name
            if is_windows == has_windows:
                filtered.append(item)
        candidates = filtered or items
        if not candidates:
            return None

        candidate = min(candidates, key=lambda item: item.get("retailPrice", float("inf")))
        return CatalogPrice(
            unit_price=Decimal(str(candidate["retailPrice"])),
            unit=candidate.get("unitOfMeasure", "1 Hour"),
            description=candidate.get("productName", "Azure Virtual Machine"),
            reference=PricingReference(
                provider="azure",
                title="Azure Retail Prices API",
                url=AZURE_PRICING_BASE_URL,
            ),
        )