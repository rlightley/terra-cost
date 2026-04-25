from __future__ import annotations

from pathlib import Path
from typing import Any

import hcl2

from terra_cost.models import TerraformResource


def _normalize_hcl_value(value: Any) -> Any:
    if isinstance(value, str) and len(value) >= 2 and value[0] == '"' and value[-1] == '"':
        return value[1:-1]
    if isinstance(value, list):
        return [_normalize_hcl_value(item) for item in value]
    if isinstance(value, dict):
        return {
            _normalize_hcl_value(key): _normalize_hcl_value(item)
            for key, item in value.items()
            if key != "__is_block__"
        }
    return value


def load_hcl_documents(paths: list[Path]) -> list[dict[str, Any]]:
    documents: list[dict[str, Any]] = []
    for path in paths:
        with path.open("r", encoding="utf-8") as handle:
            payload = _normalize_hcl_value(hcl2.load(handle))
        payload["__file_path__"] = path
        documents.append(payload)
    return documents


def extract_resources(documents: list[dict[str, Any]]) -> list[TerraformResource]:
    resources: list[TerraformResource] = []
    for document in documents:
        file_path = Path(document["__file_path__"])
        for resource_block in document.get("resource", []):
            for resource_type, definitions in resource_block.items():
                provider = resource_type.split("_", maxsplit=1)[0]
                for name, values in definitions.items():
                    resources.append(
                        TerraformResource(
                            provider=provider,
                            resource_type=resource_type,
                            name=name,
                            file_path=file_path,
                            values=values,
                        )
                    )
    return resources