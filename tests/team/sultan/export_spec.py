"""Export the tested FastAPI contract and reviewed fixture-domain boundaries."""

import json
from copy import deepcopy
from pathlib import Path

from app.core.config import settings
from app.main import app

HERE = Path(__file__).parent
PREFIX = "/api/v1"
OPERATIONS = {
    "/loans": ("post",),
    "/loans/{loan_id}": ("get",),
    "/loans/{loan_id}/return": ("post",),
    "/reservations": ("post",),
    "/fines/{fine_id}": ("get",),
    "/fines/{fine_id}/pay": ("post",),
    "/fines/{fine_id}/waive": ("post",),
}
spec = deepcopy(app.openapi())
spec["paths"] = {
    PREFIX + path: {method: spec["paths"][PREFIX + path][method] for method in methods}
    for path, methods in OPERATIONS.items()
}
# Resource identifiers are positive sequence-backed keys in the pinned database.
# Keep the domain annotation separate from FastAPI's enforced integer schema.
schemas = spec["components"]["schemas"]
for name in ("LoanCreate", "ReservationCreate"):
    for field in schemas[name]["properties"].values():
        field["x-resource-domain"] = {"minimum": 1}
for path in (route for route in OPERATIONS if "{" in route):
    for operation in spec["paths"][PREFIX + path].values():
        operation["parameters"][0]["schema"]["x-resource-domain"] = {"minimum": 1}
used_schemas = set()


def collect_refs(value):
    if isinstance(value, dict):
        ref = value.get("$ref", "")
        if ref.startswith("#/components/schemas/"):
            name = ref.rsplit("/", 1)[1]
            if name not in used_schemas:
                used_schemas.add(name)
                collect_refs(schemas[name])
        for item in value.values():
            collect_refs(item)
    elif isinstance(value, list):
        for item in value:
            collect_refs(item)


collect_refs(spec["paths"])
spec["components"]["schemas"] = {
    name: schema for name, schema in schemas.items() if name in used_schemas
}
spec["x-fixture-boundaries"] = {
    "active_count": {"exclusiveMaximum": settings.max_active_loans, "type": "integer"},
    "membership_days_remaining": {"minimum": 0, "type": "integer"},
    "return_days_late": {"minimum": 1, "type": "integer"},
}
for name, value in {"baseline": spec, "changed": deepcopy(spec)}.items():
    if name == "changed":
        value["x-fixture-boundaries"]["active_count"]["exclusiveMaximum"] = 3
        value["x-fixture-boundaries"]["membership_days_remaining"]["minimum"] = 2
    (HERE / f"openapi-{name}.json").write_text(json.dumps(value, indent=2) + "\n")
