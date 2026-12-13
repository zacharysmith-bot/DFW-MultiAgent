"""A small JSON Schema subset checker. Stdlib only.

Supports object, array, string, number, integer, boolean, null, required,
properties, additionalProperties false, items, enum, const, minLength,
maxLength, minimum, and maximum. It is for the lab's own contracts, not a
full Draft 2020-12 validator.
"""
from __future__ import annotations


def _type_ok(value, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def validate(instance, schema, path="$"):
    """Return a list of error strings. An empty list means the instance matches."""
    errors = []
    if not isinstance(schema, dict):
        return [path + " schema is not an object"]
    if "const" in schema and instance != schema["const"]:
        errors.append(path + " must equal " + repr(schema["const"]))
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(path + " must be one of " + ", ".join(repr(item) for item in schema["enum"]))
    expected = schema.get("type")
    if isinstance(expected, list):
        if not any(_type_ok(instance, item) for item in expected):
            errors.append(path + " has the wrong type")
            return errors
    elif isinstance(expected, str):
        if not _type_ok(instance, expected):
            errors.append(path + " must be " + expected)
            return errors
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(path + " is shorter than " + str(schema["minLength"]))
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(path + " is longer than " + str(schema["maxLength"]))
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(path + " is below " + str(schema["minimum"]))
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(path + " is above " + str(schema["maximum"]))
    if isinstance(instance, dict):
        required = schema.get("required") or []
        for key in required:
            if key not in instance:
                errors.append(path + "." + key + " is required")
        properties = schema.get("properties") or {}
        additional = schema.get("additionalProperties", True)
        for key, value in instance.items():
            if key in properties:
                errors.extend(validate(value, properties[key], path + "." + key))
            elif additional is False:
                errors.append(path + "." + key + " is not allowed")
    if isinstance(instance, list) and "items" in schema:
        for index, value in enumerate(instance):
            errors.extend(validate(value, schema["items"], path + "[" + str(index) + "]"))
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append(path + " needs at least " + str(schema["minItems"]) + " items")
    return errors
