from __future__ import annotations

from collections.abc import Iterable

from terra_cost.models import PricingReference


class DocumentationResearchService:
    def __init__(self) -> None:
        self._references: dict[str, list[PricingReference]] = {
            "aws": [
                PricingReference(
                    provider="aws",
                    title="AWS Price List Bulk API",
                    url="https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/index.json",
                )
            ],
            "azure": [
                PricingReference(
                    provider="azure",
                    title="Azure Retail Prices API",
                    url="https://prices.azure.com/api/retail/prices",
                )
            ],
            "google": [
                PricingReference(
                    provider="google",
                    title="GCP Cloud Billing Catalog API",
                    url="https://cloudbilling.googleapis.com/v1/services",
                )
            ],
            "gcp": [
                PricingReference(
                    provider="gcp",
                    title="GCP Cloud Billing Catalog API",
                    url="https://cloudbilling.googleapis.com/v1/services",
                )
            ],
        }

    def default_references(self, provider: str) -> list[PricingReference]:
        return list(self._references.get(provider, []))

    def extend(self, provider: str, references: Iterable[PricingReference]) -> None:
        self._references.setdefault(provider, []).extend(references)