"""Mali validator podskupa JSON Scheme (draft 2020-12), samo standardna biblioteka.

Podržano: type, required, properties, additionalProperties (bool), pattern, enum,
const, minLength, maxLength, minimum, items, minItems, format (date, date-time).
"""
import re
from datetime import date, datetime
from typing import Any, List

TYPES = {
    "object": dict, "array": list, "string": str, "boolean": bool,
    "integer": int, "number": (int, float), "null": type(None),
}


def _is_type(value, t):
    if t in ("integer", "number") and isinstance(value, bool):
        return False
    return isinstance(value, TYPES[t])


def validate(value: Any, schema: dict, path: str = "$") -> List[str]:
    errs: List[str] = []
    t = schema.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(_is_type(value, x) for x in ts):
            return [f"{path}: očekivan tip {'/'.join(ts)}"]
    if "const" in schema and value != schema["const"]:
        errs.append(f"{path}: očekivana vrijednost {schema['const']!r}")
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: vrijednost nije među dopuštenima {schema['enum']}")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errs.append(f"{path}: prekratko")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errs.append(f"{path}: predugo")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errs.append(f"{path}: ne odgovara uzorku {schema['pattern']}")
        fmt = schema.get("format")
        try:
            if fmt == "date":
                date.fromisoformat(value)
            elif fmt == "date-time":
                datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            errs.append(f"{path}: neispravan format {fmt}")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errs.append(f"{path}: manje od {schema['minimum']}")
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                errs.append(f"{path}: nedostaje polje {k!r}")
        props = schema.get("properties", {})
        for k, v in value.items():
            if k in props:
                errs.extend(validate(v, props[k], f"{path}.{k}"))
            elif schema.get("additionalProperties") is False:
                errs.append(f"{path}: nepoznato polje {k!r}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errs.append(f"{path}: premalo elemenata")
        if "items" in schema:
            for i, item in enumerate(value):
                errs.extend(validate(item, schema["items"], f"{path}[{i}]"))
    return errs
