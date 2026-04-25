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

    def suggest_assumptions(
        self,
        resource_type: str,
        *,
        missing_fields: list[str] | None = None,
        ambiguity_notes: list[str] | None = None,
    ) -> list[str]:
        if not self.enabled:
            return []
        missing_fields = sorted(missing_fields or [])
        ambiguity_notes = ambiguity_notes or []
        if not missing_fields and not ambiguity_notes:
            return []

        prompt_parts = [
            "You are assisting a Terraform cost estimator.",
            f"Create short, concrete assumption bullets for resource type {resource_type}.",
        ]
        if missing_fields:
            prompt_parts.append(f"Missing pricing inputs: {', '.join(missing_fields)}.")
        if ambiguity_notes:
            prompt_parts.append(f"Pricing ambiguities: {'; '.join(ambiguity_notes)}.")
        prompt_parts.append("Return only bullet lines, each under 18 words.")

        prompt = (
            " ".join(prompt_parts)
        )
        response = self._client.responses.create(
            model=self._settings.openai_model,
            input=prompt,
        )
        text = response.output_text.strip()
        return [line.strip("- ") for line in text.splitlines() if line.strip()]