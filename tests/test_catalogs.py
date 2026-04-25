from decimal import Decimal

import httpx
import pytest

from terra_cost.pricing.catalogs import AWSPriceListClient, AzureRetailPricesClient


@pytest.mark.asyncio
async def test_aws_ec2_catalog_returns_hourly_price() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/offers/v1.0/aws/index.json"):
            return httpx.Response(
                200,
                json={
                    "offers": {"AmazonEC2": {"currentVersionUrl": "/offers/v1.0/aws/AmazonEC2/current/index.json"}}
                },
            )
        return httpx.Response(
            200,
            json={
                "products": {
                    "SKU1": {
                        "attributes": {
                            "instanceType": "t3.micro",
                            "regionCode": "us-east-1",
                            "operatingSystem": "Linux",
                            "tenancy": "Shared",
                            "preInstalledSw": "NA",
                            "capacitystatus": "Used",
                        }
                    }
                },
                "terms": {
                    "OnDemand": {
                        "SKU1": {
                            "SKU1.term": {
                                "priceDimensions": {
                                    "SKU1.term.dim": {
                                        "unit": "Hrs",
                                        "description": "Linux/UNIX usage",
                                        "pricePerUnit": {"USD": "0.0104"},
                                    }
                                }
                            }
                        }
                    }
                },
            },
        )

    transport = httpx.MockTransport(handler)
    client = AWSPriceListClient(client=httpx.AsyncClient(transport=transport))

    quote = await client.ec2_ondemand_hourly(instance_type="t3.micro", region_code="us-east-1")

    assert quote is not None
    assert quote.unit_price == Decimal("0.0104")


@pytest.mark.asyncio
async def test_azure_vm_catalog_returns_hourly_price() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "Items": [
                    {
                        "retailPrice": 0.0207,
                        "unitOfMeasure": "1 Hour",
                        "productName": "Virtual Machines BS Series",
                    }
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    client = AzureRetailPricesClient(client=httpx.AsyncClient(transport=transport))

    quote = await client.vm_hourly(arm_sku_name="Standard_B1ms", arm_region_name="eastus", is_windows=False)

    assert quote is not None
    assert quote.unit_price == Decimal("0.0207")