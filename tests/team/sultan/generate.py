"""Generate schema-driven equivalence classes and three-point integer boundaries."""

import argparse
import json
from pathlib import Path
from typing import Any


def integer_cases(
    schema: dict[str, Any], required: bool = True, *, json_body: bool = False
) -> dict[str, Any]:
    variants = schema.get("anyOf", [schema])
    integer = next(item for item in variants if item["type"] == "integer")
    cases: dict[str, Any] = {
        "existing_integer": "$existing",
        "missing_positive_integer": "$missing",
        "negative_integer": -1,
        "coercible_integer_string": "$numeric_string",
        "non_numeric": "not-an-id",
        "non_integral": 1.5,
        "object": {},
        "null": None,
    }
    if json_body:
        cases.update({"array": [], "coercible_integral_number": "$numeric_float"})
    if not required:
        cases["omitted"] = "$omit"
    cases.update(boundary_cases(integer | schema.get("x-resource-domain", {})))
    return cases


def boundary_cases(schema: dict[str, Any]) -> dict[str, int]:
    return {
        f"{bound}_{offset:+d}": schema[bound] + offset
        for bound in ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum")
        if bound in schema
        for offset in (-1, 0, 1)
    }


def generate(spec: dict[str, Any]) -> dict[str, Any]:
    inputs = {}
    for path, methods in spec["paths"].items():
        for method, operation in methods.items():
            fields = {}
            for param in operation.get("parameters", []):
                fields[param["name"]] = integer_cases(param["schema"], param["required"])
            if "requestBody" in operation:
                body = operation["requestBody"]["content"]["application/json"]["schema"]
                schema_name = body["$ref"].split("/")[-1]
                body = spec["components"]["schemas"][schema_name]
                for name, schema in body["properties"].items():
                    fields[name] = integer_cases(schema, name in body["required"], json_body=True)
                    if name in body["required"]:
                        fields[name]["omitted"] = "$omit"
            inputs[f"{method.upper()} {path}"] = fields
    return {
        "inputs": inputs,
        "boundaries": {
            name: boundary_cases(schema) for name, schema in spec["x-fixture-boundaries"].items()
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("spec", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(generate(json.loads(args.spec.read_text())), indent=2) + "\n")
