from __future__ import annotations

from dataclasses import asdict, dataclass, fields, is_dataclass
from datetime import date, datetime, timezone
from enum import Enum
import re
from typing import Any, Mapping, TypeVar, get_type_hints


class ValidationError(ValueError):
    """Raised when canonical demo data violates an invariant."""


class FacilityType(str, Enum):
    FACTORY = "factory"
    WAREHOUSE = "warehouse"


class PurchaseOrderStatus(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class Product:
    id: str
    sku: str
    name: str
    unit: str
    unit_cost_cents: int
    margin_cents: int
    case_pack: int

    def validate(self) -> None:
        _required_strings(self)
        _nonnegative(self, "unit_cost_cents", "margin_cents")
        _positive(self, "case_pack")


@dataclass(frozen=True)
class Supplier:
    id: str
    name: str
    location: str
    lead_days: int
    active: bool

    def validate(self) -> None:
        _required_strings(self)
        _nonnegative(self, "lead_days")


@dataclass(frozen=True)
class Facility:
    id: str
    type: FacilityType
    name: str
    timezone: str
    capacity_units: int

    def validate(self) -> None:
        _required_strings(self, exclude={"type"})
        _positive(self, "capacity_units")


@dataclass(frozen=True)
class Inventory:
    facility_id: str
    sku: str
    on_hand: int
    reserved: int
    safety_stock: int
    version: int

    def validate(self) -> None:
        _required_strings(self)
        _nonnegative(self, "on_hand", "reserved", "safety_stock")
        _positive(self, "version")
        if self.reserved > self.on_hand:
            raise ValidationError("reserved inventory cannot exceed on_hand")


@dataclass(frozen=True)
class PurchaseOrder:
    id: str
    supplier_id: str
    destination_id: str
    status: PurchaseOrderStatus
    version: int

    def validate(self) -> None:
        _required_strings(self, exclude={"status"})
        _positive(self, "version")


@dataclass(frozen=True)
class PurchaseOrderLine:
    id: str
    po_id: str
    sku: str
    ordered_qty: int
    received_qty: int
    agreed_unit_cost_cents: int
    due_day: date

    def validate(self) -> None:
        _required_strings(self, exclude={"due_day"})
        _positive(self, "ordered_qty")
        _nonnegative(self, "received_qty", "agreed_unit_cost_cents")
        if self.received_qty > self.ordered_qty:
            raise ValidationError("received_qty cannot exceed ordered_qty")


@dataclass(frozen=True)
class SupplierEvent:
    classification: str
    event_id: str
    source: str
    occurred_at: datetime
    payload: str

    def validate(self) -> None:
        _required_strings(self, exclude={"occurred_at"})
        if self.classification != "synthetic":
            raise ValidationError("supplier event classification must be synthetic")
        if self.source != "fixture-provider-replay":
            raise ValidationError("supplier event source must be fixture-provider-replay")
        if self.occurred_at.tzinfo is None or self.occurred_at.utcoffset() != timezone.utc.utcoffset(self.occurred_at):
            raise ValidationError("occurred_at must be an explicit UTC timestamp")


T = TypeVar("T")


def strict_from_dict(model: type[T], value: Mapping[str, Any]) -> T:
    if not isinstance(value, Mapping):
        raise ValidationError(f"{model.__name__} must be an object")
    expected = {field.name for field in fields(model)}
    supplied = set(value)
    if supplied != expected:
        missing = sorted(expected - supplied)
        extra = sorted(supplied - expected)
        raise ValidationError(f"schema mismatch: missing={missing}, extra={extra}")
    converted: dict[str, Any] = {}
    hints = get_type_hints(model)
    try:
        for field in fields(model):
            converted[field.name] = _strict_value(field.name, value[field.name], hints[field.name])
        instance = model(**converted)
        instance.validate()  # type: ignore[attr-defined]
        return instance
    except ValidationError:
        raise
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"invalid {model.__name__}: {exc}") from exc


def canonical_dict(value: Any) -> dict[str, Any]:
    if not is_dataclass(value):
        raise TypeError("canonical_dict expects a dataclass instance")
    result = asdict(value)
    for key, item in result.items():
        if isinstance(item, (date, Enum)):
            result[key] = item.value if isinstance(item, Enum) else item.isoformat()
    return result


def _required_strings(value: Any, exclude: set[str] | None = None) -> None:
    excluded = exclude or set()
    hints = get_type_hints(type(value))
    for field in fields(value):
        item = getattr(value, field.name)
        if field.name not in excluded and hints[field.name] is str:
            if type(item) is not str or not item.strip():
                raise ValidationError(f"{field.name} must be a non-empty string")


def _nonnegative(value: Any, *names: str) -> None:
    for name in names:
        item = getattr(value, name)
        if type(item) is not int or item < 0:
            raise ValidationError(f"{name} must be a nonnegative integer")


def _positive(value: Any, *names: str) -> None:
    for name in names:
        item = getattr(value, name)
        if type(item) is not int or item <= 0:
            raise ValidationError(f"{name} must be a positive integer")


def _strict_value(name: str, value: Any, expected: type[Any]) -> Any:
    if expected is str:
        if type(value) is not str:
            raise ValidationError(f"{name} must be a string")
        return value
    if expected is int:
        if type(value) is not int:
            raise ValidationError(f"{name} must be an integer")
        return value
    if expected is bool:
        if type(value) is not bool:
            raise ValidationError(f"{name} must be a boolean")
        return value
    if expected is date:
        if type(value) is not str or re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is None:
            raise ValidationError(f"{name} must be an ISO date (YYYY-MM-DD)")
        return date.fromisoformat(value)
    if expected is datetime:
        if type(value) is not str or not value.endswith("Z"):
            raise ValidationError(f"{name} must be an ISO UTC timestamp ending in Z")
        return datetime.fromisoformat(value[:-1] + "+00:00")
    if isinstance(expected, type) and issubclass(expected, Enum):
        if type(value) is not str:
            raise ValidationError(f"{name} must be a string enum value")
        try:
            return expected(value)
        except ValueError as exc:
            allowed = ", ".join(item.value for item in expected)
            raise ValidationError(f"{name} must be one of: {allowed}") from exc
    raise ValidationError(f"unsupported schema type for {name}: {expected}")
