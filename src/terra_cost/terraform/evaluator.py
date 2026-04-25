from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from terra_cost.models import TerraformResource, TerraformScanResult

INTERPOLATION_PATTERN = re.compile(r"\$\{([^}]+)\}")


@dataclass
class EvaluationContext:
    variables: dict[str, Any] = field(default_factory=dict)
    locals: dict[str, Any] = field(default_factory=dict)
    modules: dict[str, dict[str, Any]] = field(default_factory=dict)
    providers: dict[str, dict[str, Any]] = field(default_factory=dict)


@dataclass
class ModuleEvaluation:
    resources: list[TerraformResource]
    outputs: dict[str, Any]
    providers: dict[str, dict[str, Any]]


def evaluate_terraform_project(root: Path, documents: list[dict[str, Any]]) -> TerraformScanResult:
    grouped = _group_documents_by_directory(documents)
    evaluation = _evaluate_module(root.resolve(), grouped, input_vars={}, inherited_providers={})
    return TerraformScanResult(resources=evaluation.resources)


def _group_documents_by_directory(documents: list[dict[str, Any]]) -> dict[Path, list[dict[str, Any]]]:
    grouped: dict[Path, list[dict[str, Any]]] = {}
    for document in documents:
        directory = Path(document["__file_path__"]).resolve().parent
        grouped.setdefault(directory, []).append(document)
    return grouped


def _evaluate_module(
    module_dir: Path,
    grouped_documents: dict[Path, list[dict[str, Any]]],
    *,
    input_vars: dict[str, Any],
    inherited_providers: dict[str, dict[str, Any]],
) -> ModuleEvaluation:
    documents = grouped_documents.get(module_dir, [])
    variables = _resolve_variables(documents, input_vars)
    context = EvaluationContext(variables=variables, providers=copy.deepcopy(inherited_providers))
    context.providers = _resolve_provider_configs(documents, context, inherited_providers)
    context.locals = _resolve_locals(documents, context)

    child_resources: list[TerraformResource] = []
    child_modules = _resolve_modules(documents, module_dir, grouped_documents, context)
    context.modules = {name: result.outputs for name, result in child_modules.items()}
    context.locals = _resolve_locals(documents, context)

    for child in child_modules.values():
        child_resources.extend(child.resources)

    resources = _resolve_resources(documents, context)
    outputs = _resolve_outputs(documents, context)
    return ModuleEvaluation(resources=[*child_resources, *resources], outputs=outputs, providers=context.providers)


def _resolve_variables(documents: list[dict[str, Any]], input_vars: dict[str, Any]) -> dict[str, Any]:
    values: dict[str, Any] = {}
    for document in documents:
        for variable_block in document.get("variable", []):
            for name, config in variable_block.items():
                values.setdefault(name, config.get("default"))
    values.update(input_vars)
    return values


def _resolve_provider_configs(
    documents: list[dict[str, Any]],
    context: EvaluationContext,
    inherited_providers: dict[str, dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    providers = copy.deepcopy(inherited_providers)
    for document in documents:
        for provider_block in document.get("provider", []):
            for provider_name, config in provider_block.items():
                providers[provider_name] = _resolve_value(config, context)
    return providers


def _resolve_locals(documents: list[dict[str, Any]], context: EvaluationContext) -> dict[str, Any]:
    locals_map: dict[str, Any] = {}
    for _ in range(8):
        changed = False
        nested_context = EvaluationContext(
            variables=context.variables,
            locals={**locals_map},
            modules=context.modules,
            providers=context.providers,
        )
        for document in documents:
            for locals_block in document.get("locals", []):
                for name, raw_value in locals_block.items():
                    resolved = _resolve_value(raw_value, nested_context)
                    if locals_map.get(name) != resolved:
                        locals_map[name] = resolved
                        nested_context.locals[name] = resolved
                        changed = True
        if not changed:
            break
    return locals_map


def _resolve_modules(
    documents: list[dict[str, Any]],
    module_dir: Path,
    grouped_documents: dict[Path, list[dict[str, Any]]],
    context: EvaluationContext,
) -> dict[str, ModuleEvaluation]:
    resolved: dict[str, ModuleEvaluation] = {}
    pending: dict[str, dict[str, Any]] = {}
    for document in documents:
        for module_block in document.get("module", []):
            pending.update(module_block)

    for _ in range(len(pending) + 1):
        progress = False
        for module_name, config in list(pending.items()):
            source = _resolve_value(config.get("source"), context)
            if not isinstance(source, str):
                continue
            module_source = (module_dir / source).resolve()
            if not module_source.exists() or module_source not in grouped_documents:
                continue

            input_vars = {
                key: _resolve_value(value, context)
                for key, value in config.items()
                if key not in {"source", "providers"}
            }
            if _contains_unresolved(input_vars):
                continue

            child = _evaluate_module(
                module_source,
                grouped_documents,
                input_vars=input_vars,
                inherited_providers=context.providers,
            )
            resolved[module_name] = child
            context.modules[module_name] = child.outputs
            progress = True
            del pending[module_name]

        if not pending or not progress:
            break

    return resolved


def _resolve_resources(documents: list[dict[str, Any]], context: EvaluationContext) -> list[TerraformResource]:
    resources: list[TerraformResource] = []
    for document in documents:
        file_path = Path(document["__file_path__"])
        for resource_block in document.get("resource", []):
            for resource_type, definitions in resource_block.items():
                provider = resource_type.split("_", maxsplit=1)[0]
                provider_config = copy.deepcopy(context.providers.get(provider, {}))
                for name, values in definitions.items():
                    resources.append(
                        TerraformResource(
                            provider=provider,
                            resource_type=resource_type,
                            name=name,
                            file_path=file_path,
                            values=_resolve_value(values, context),
                            provider_config=provider_config,
                        )
                    )
    return resources


def _resolve_outputs(documents: list[dict[str, Any]], context: EvaluationContext) -> dict[str, Any]:
    outputs: dict[str, Any] = {}
    for document in documents:
        for output_block in document.get("output", []):
            for name, config in output_block.items():
                outputs[name] = _resolve_value(config.get("value"), context)
    return outputs


def _resolve_value(value: Any, context: EvaluationContext) -> Any:
    if isinstance(value, dict):
        return {key: _resolve_value(item, context) for key, item in value.items()}
    if isinstance(value, list):
        return [_resolve_value(item, context) for item in value]
    if not isinstance(value, str):
        return value

    full_match = INTERPOLATION_PATTERN.fullmatch(value)
    if full_match:
        resolved = _lookup_expression(full_match.group(1), context)
        return copy.deepcopy(resolved) if resolved is not None else value

    def replace_match(match: re.Match[str]) -> str:
        resolved = _lookup_expression(match.group(1), context)
        return str(resolved) if resolved is not None else match.group(0)

    return INTERPOLATION_PATTERN.sub(replace_match, value)


def _lookup_expression(expression: str, context: EvaluationContext) -> Any:
    parts = expression.strip().split(".")
    if not parts:
        return None
    if parts[0] == "var" and len(parts) > 1:
        return _deep_get(context.variables, parts[1:])
    if parts[0] == "local" and len(parts) > 1:
        return _deep_get(context.locals, parts[1:])
    if parts[0] == "module" and len(parts) > 2:
        module_name = parts[1]
        return _deep_get(context.modules.get(module_name, {}), parts[2:])
    return None


def _deep_get(value: Any, parts: list[str]) -> Any:
    current = value
    for part in parts:
        if isinstance(current, dict) and part in current:
            current = current[part]
            continue
        return None
    return current


def _contains_unresolved(value: Any) -> bool:
    if isinstance(value, str):
        return bool(INTERPOLATION_PATTERN.search(value))
    if isinstance(value, list):
        return any(_contains_unresolved(item) for item in value)
    if isinstance(value, dict):
        return any(_contains_unresolved(item) for item in value.values())
    return False