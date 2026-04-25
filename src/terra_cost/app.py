from __future__ import annotations

from pathlib import Path

from terra_cost.ai.openai_client import OpenAIInferenceService
from terra_cost.config import settings
from terra_cost.docs.research import DocumentationResearchService
from terra_cost.models import EstimateReport, TerraformResource
from terra_cost.pricing.engine import PricingEngine
from terra_cost.pricing.providers import build_provider_registry
from terra_cost.terraform.discovery import discover_terraform_files
from terra_cost.terraform.evaluator import evaluate_terraform_project
from terra_cost.terraform.loader import load_hcl_documents


def scan(root: Path) -> list[TerraformResource]:
    terraform_files = discover_terraform_files(root)
    documents = load_hcl_documents(terraform_files)
    return evaluate_terraform_project(root, documents).resources


async def estimate(root: Path) -> EstimateReport:
    resources = scan(root)
    docs = DocumentationResearchService()
    inference = OpenAIInferenceService(settings)
    engine = PricingEngine(providers=build_provider_registry(inference), docs=docs)
    return await engine.estimate_resources(root, resources)