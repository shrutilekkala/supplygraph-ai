from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .models import (
    Facility,
    Inventory,
    Product,
    PurchaseOrder,
    PurchaseOrderLine,
    SupplierEvent,
    Supplier,
    ValidationError,
    canonical_dict,
    strict_from_dict,
)


MODELS = {
    "products": Product,
    "suppliers": Supplier,
    "facilities": Facility,
    "inventory": Inventory,
    "purchase_orders": PurchaseOrder,
    "po_lines": PurchaseOrderLine,
}


def load_and_validate_fixture(path: Path) -> dict[str, list[Any]]:
    return validate_fixture(_load_json(path))


def validate_fixture(raw: Any) -> dict[str, list[Any]]:
    if not isinstance(raw, dict):
        raise ValidationError("demo fixture must be an object")
    expected = {"classification", "seed", *MODELS}
    if set(raw) != expected:
        raise ValidationError(f"fixture schema mismatch: missing={sorted(expected - set(raw))}, extra={sorted(set(raw) - expected)}")
    if type(raw["seed"]) is not int or raw["seed"] != 42 or raw["classification"] != "synthetic":
        raise ValidationError("demo fixture must declare synthetic classification and integer seed 42")
    try:
        parsed = {
            collection: [strict_from_dict(model, item) for item in _require_list(raw, collection)]
            for collection, model in MODELS.items()
        }
    except (KeyError, TypeError) as exc:
        raise ValidationError(f"invalid fixture collection: {exc}") from exc
    _validate_integrity(parsed)
    return parsed


def load_and_validate_supplier_event(path: Path) -> SupplierEvent:
    return validate_supplier_event(_load_json(path))


def validate_supplier_event(raw: Any) -> SupplierEvent:
    return strict_from_dict(SupplierEvent, raw)


def canonical_fixture_hash(parsed: dict[str, list[Any]]) -> str:
    payload = {
        key: [canonical_dict(item) for item in values]
        for key, values in sorted(parsed.items())
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


def _validate_integrity(parsed: dict[str, list[Any]]) -> None:
    _unique(parsed["products"], lambda item: item.id, "product id")
    _unique(parsed["products"], lambda item: item.sku, "product SKU")
    _unique(parsed["suppliers"], lambda item: item.id, "supplier id")
    _unique(parsed["facilities"], lambda item: item.id, "facility id")
    _unique(parsed["purchase_orders"], lambda item: item.id, "purchase order id")
    _unique(parsed["po_lines"], lambda item: item.id, "purchase order line id")
    _unique(parsed["inventory"], lambda item: (item.facility_id, item.sku), "inventory facility/SKU")
    product_skus = {item.sku for item in parsed["products"]}
    supplier_ids = {item.id for item in parsed["suppliers"]}
    facility_ids = {item.id for item in parsed["facilities"]}
    po_ids = {item.id for item in parsed["purchase_orders"]}
    for item in parsed["inventory"]:
        if item.sku not in product_skus or item.facility_id not in facility_ids:
            raise ValidationError("inventory has an invalid product or facility reference")
    for item in parsed["purchase_orders"]:
        if item.supplier_id not in supplier_ids or item.destination_id not in facility_ids:
            raise ValidationError("purchase order has an invalid supplier or destination reference")
    for item in parsed["po_lines"]:
        if item.po_id not in po_ids or item.sku not in product_skus:
            raise ValidationError("PO line has an invalid purchase order or SKU reference")
    capacity = {item.id: item.capacity_units for item in parsed["facilities"]}
    inventory_totals: dict[str, int] = {facility_id: 0 for facility_id in capacity}
    for item in parsed["inventory"]:
        inventory_totals[item.facility_id] += item.on_hand
    for facility_id, total in inventory_totals.items():
        if total > capacity[facility_id]:
            raise ValidationError(f"inventory at {facility_id} exceeds facility capacity")


def _unique(items: list[Any], key: Any, label: str) -> None:
    seen: set[Any] = set()
    for item in items:
        value = key(item)
        if value in seen:
            raise ValidationError(f"duplicate {label}: {value}")
        seen.add(value)


def _require_list(raw: dict[str, Any], key: str) -> list[Any]:
    value = raw[key]
    if not isinstance(value, list):
        raise ValidationError(f"{key} must be a list")
    return value


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValidationError(f"unable to load valid JSON from {path.name}: {exc}") from exc
