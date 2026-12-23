"""Validate JSON against the subset of JSON Schema that `bun run emit-schema` produces (stdlib only)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

SCHEMAS = Path(__file__).resolve().parents[1] / "schemas"
_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}


def load(name: str) -> Dict[str, Any]:
    return json.loads((SCHEMAS / f"{name}.v3.schema.json").read_text(encoding="utf-8"))


def _is_type(value: Any, kind: str) -> bool:
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, _TYPES[kind])


def check(value: Any, schema: Dict[str, Any], root: Dict[str, Any] = None, path: str = "$") -> List[str]:
    """Return `path: problem` strings; an empty list means valid."""
    root = root or schema
    if "$ref" in schema:
        return check(value, root["$defs"][schema["$ref"].rsplit("/", 1)[1]], root, path)
    for key in ("anyOf", "oneOf"):
        if key in schema:
            attempts = [check(value, option, root, path) for option in schema[key]]
            if any(not errors for errors in attempts):
                return []
            # Report the branch that got furthest, which is the non-null one for nullable fields.
            described = [e for e, option in zip(attempts, schema[key]) if option.get("type") != "null"]
            return min(described or attempts, key=len)
    if "const" in schema and value != schema["const"]:
        return [f"{path}: expected {schema['const']!r}, found {value!r}"]
    if "enum" in schema and value not in schema["enum"]:
        return [f"{path}: {value!r} is not one of {', '.join(map(str, schema['enum']))}"]
    kind = schema.get("type")
    kinds = [kind] if isinstance(kind, str) else kind
    if kinds and not any(_is_type(value, k) for k in kinds):
        return [f"{path}: expected {' or '.join(kinds)}, found {type(value).__name__}"]
    errors: List[str] = []
    if isinstance(value, str) and len(value) < schema.get("minLength", 0):
        errors.append(f"{path}: must not be empty")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if value < schema.get("minimum", value) or value > schema.get("maximum", value):
            errors.append(f"{path}: {value} is out of range")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: needs at least {schema['minItems']} items")
        prefix = schema.get("prefixItems", [])
        for index, item in enumerate(value):
            rule = prefix[index] if index < len(prefix) else schema.get("items")
            if isinstance(rule, dict):
                errors += check(item, rule, root, f"{path}[{index}]")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                errors.append(f"{path}.{name}: required field is missing")
        extra = schema.get("additionalProperties", True)
        for name, item in value.items():
            if name in properties:
                errors += check(item, properties[name], root, f"{path}.{name}")
            elif extra is False:
                errors.append(f"{path}.{name}: unknown field (check the spelling against the schema)")
            elif isinstance(extra, dict):
                errors += check(item, extra, root, f"{path}.{name}")
    return errors
