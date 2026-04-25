from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-5-mini", alias="TERRA_COST_MODEL")
    currency: str = Field(default="USD", alias="TERRA_COST_CURRENCY")
    clouds_csv: str = Field(default="aws,azure,gcp", alias="TERRA_COST_CLOUDS")
    enable_ai: bool = Field(default=True, alias="TERRA_COST_ENABLE_AI")
    enable_doc_research: bool = Field(default=True, alias="TERRA_COST_ENABLE_DOC_RESEARCH")

    @property
    def enabled_clouds(self) -> list[str]:
        return [part.strip() for part in self.clouds_csv.split(",") if part.strip()]


settings = Settings()