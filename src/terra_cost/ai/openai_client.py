from __future__ import annotations

from openai import OpenAI

from terra_cost.config import Settings


class OpenAIInferenceService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = OpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None

    @property
    def enabled(self) -> bool:
        return self._settings.enable_ai and self._client is not None

    def summarize_missing_inputs(self, resource_type: str, values: dict) -> list[str]:
        if not self.enabled:
            return ["AI inference disabled or OPENAI_API_KEY not configured."]
        missing_keys = sorted(key for key, value in values.items() if value in (None, "", [], {}))
        if not missing_keys:
            return []
        prompt = (
            "You are assisting a Terraform cost estimator. "
            f"List concise pricing assumptions for a {resource_type} resource when these attributes are missing: "
            f"{', '.join(missing_keys)}."
        )
        response = self._client.responses.create(
            model=self._settings.openai_model,
            input=prompt,
        )
        text = response.output_text.strip()
        return [line.strip("- ") for line in text.splitlines() if line.strip()]