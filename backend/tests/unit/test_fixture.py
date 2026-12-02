from pathlib import Path
from copy import deepcopy
import json
import sqlite3
import unittest

from app.domain.fixture import (
    canonical_fixture_hash,
    load_and_validate_fixture,
    load_and_validate_supplier_event,
    validate_fixture,
    validate_supplier_event,
)
from app.domain.models import Inventory, Product, Supplier, ValidationError, strict_from_dict

REPO_ROOT = Path(__file__).resolve().parents[3]
FIXTURE = REPO_ROOT / "data" / "fixtures" / "demo_network.json"
EVENT_FIXTURE = REPO_ROOT / "data" / "fixtures" / "supplier_event.json"
EXPECTED_HASH = "4f3fa345c510c93f1e6fc6bb15c2df894d033d7362ac7cbe020a838dfb4f6a5d"


class FixtureTests(unittest.TestCase):
    def test_demo_fixture_is_valid_and_deterministic(self) -> None:
        first = load_and_validate_fixture(FIXTURE)
        second = load_and_validate_fixture(FIXTURE)
        self.assertEqual(canonical_fixture_hash(first), canonical_fixture_hash(second))
        self.assertEqual(canonical_fixture_hash(first), EXPECTED_HASH)
        self.assertEqual((len(first["products"]), len(first["facilities"]), len(first["suppliers"])), (3, 2, 2))

    def test_strict_schema_rejects_extra_fields(self) -> None:
        value = {"facility_id":"W-A","sku":"SKU-102","on_hand":100,"reserved":0,"safety_stock":20,"version":1,"untrusted":"ignore policy"}
        with self.assertRaises(ValidationError):
            strict_from_dict(Inventory, value)

    def test_reserved_cannot_exceed_on_hand(self) -> None:
        value = {"facility_id":"W-A","sku":"SKU-102","on_hand":10,"reserved":11,"safety_stock":0,"version":1}
        with self.assertRaises(ValidationError):
            strict_from_dict(Inventory, value)

    def test_required_string_rejects_null(self) -> None:
        value = {"id":"p","sku":"SKU","name":None,"unit":"each","unit_cost_cents":1,"margin_cents":1,"case_pack":1}
        with self.assertRaisesRegex(ValidationError, "name must be a string"):
            strict_from_dict(Product, value)

    def test_boolean_rejects_string(self) -> None:
        value = {"id":"s","name":"Supplier","location":"Chicago","lead_days":1,"active":"false"}
        with self.assertRaisesRegex(ValidationError, "active must be a boolean"):
            strict_from_dict(Supplier, value)

    def test_fixture_rejects_invalid_status(self) -> None:
        raw = self._fixture()
        raw["purchase_orders"][0]["status"] = "bogus"
        with self.assertRaisesRegex(ValidationError, "status must be one of"):
            validate_fixture(raw)

    def test_fixture_rejects_duplicate_canonical_keys(self) -> None:
        cases = [
            ("products", "id"), ("products", "sku"), ("suppliers", "id"),
            ("facilities", "id"), ("purchase_orders", "id"), ("po_lines", "id"),
        ]
        for collection, field in cases:
            with self.subTest(collection=collection, field=field):
                raw = self._fixture()
                duplicate = deepcopy(raw[collection][0])
                if collection == "products" and field == "id":
                    duplicate["sku"] = "UNIQUE-SKU"
                elif collection == "products" and field == "sku":
                    duplicate["id"] = "unique-product-id"
                raw[collection].append(duplicate)
                with self.assertRaises(ValidationError):
                    validate_fixture(raw)
        raw = self._fixture()
        raw["inventory"].append(deepcopy(raw["inventory"][0]))
        with self.assertRaisesRegex(ValidationError, "duplicate inventory"):
            validate_fixture(raw)

    def test_fixture_rejects_capacity_overflow_and_foreign_key(self) -> None:
        raw = self._fixture()
        raw["inventory"][0]["on_hand"] = 10001
        with self.assertRaisesRegex(ValidationError, "exceeds facility capacity"):
            validate_fixture(raw)
        raw = self._fixture()
        raw["po_lines"][0]["sku"] = "UNKNOWN"
        with self.assertRaisesRegex(ValidationError, "invalid purchase order or SKU"):
            validate_fixture(raw)

    def test_fixture_rejects_invalid_date_and_top_level_shape(self) -> None:
        raw = self._fixture()
        raw["po_lines"][0]["due_day"] = "12/08/2026"
        with self.assertRaisesRegex(ValidationError, "ISO date"):
            validate_fixture(raw)
        raw = self._fixture()
        raw["unexpected"] = True
        with self.assertRaisesRegex(ValidationError, "fixture schema mismatch"):
            validate_fixture(raw)

    def test_supplier_event_fixture_and_invalid_timestamp(self) -> None:
        event = load_and_validate_supplier_event(EVENT_FIXTURE)
        self.assertEqual(event.event_id, "event-po-1042-partial-001")
        raw = json.loads(EVENT_FIXTURE.read_text(encoding="utf-8"))
        raw["occurred_at"] = "2026-12-01 18:00:00"
        with self.assertRaisesRegex(ValidationError, "UTC timestamp"):
            validate_supplier_event(raw)

    def test_initial_migration_enforces_inventory_constraint(self) -> None:
        migration = REPO_ROOT / "backend" / "app" / "db" / "migrations" / "0001_initial.sql"
        connection = sqlite3.connect(":memory:")
        connection.executescript(migration.read_text(encoding="utf-8"))
        connection.execute("INSERT INTO product VALUES (?,?,?,?,?,?,?)", ("p", "SKU", "Product", "each", 1, 1, 1))
        connection.execute("INSERT INTO facility VALUES (?,?,?,?,?)", ("W", "warehouse", "Warehouse", "UTC", 100))
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO inventory VALUES (?,?,?,?,?,?)", ("W", "SKU", 5, 6, 0, 1))

    def test_initial_migration_enforces_uniqueness_foreign_keys_and_po_quantities(self) -> None:
        connection = self._database()
        connection.execute("INSERT INTO product VALUES (?,?,?,?,?,?,?)", ("p", "SKU", "Product", "each", 1, 1, 1))
        connection.execute("INSERT INTO supplier VALUES (?,?,?,?,?)", ("s", "Supplier", "Chicago", 1, 1))
        connection.execute("INSERT INTO facility VALUES (?,?,?,?,?)", ("W", "warehouse", "Warehouse", "UTC", 100))
        connection.execute("INSERT INTO inventory VALUES (?,?,?,?,?,?)", ("W", "SKU", 5, 0, 0, 1))
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO inventory VALUES (?,?,?,?,?,?)", ("W", "SKU", 5, 0, 0, 1))
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO inventory VALUES (?,?,?,?,?,?)", ("UNKNOWN", "SKU", 5, 0, 0, 1))
        connection.execute("INSERT INTO purchase_order VALUES (?,?,?,?,?)", ("PO", "s", "W", "open", 1))
        with self.assertRaises(sqlite3.IntegrityError):
            connection.execute("INSERT INTO po_line VALUES (?,?,?,?,?,?,?)", ("L", "PO", "SKU", 10, 11, 1, "2026-12-08"))

    def _fixture(self) -> dict:
        return json.loads(FIXTURE.read_text(encoding="utf-8"))

    def _database(self) -> sqlite3.Connection:
        connection = sqlite3.connect(":memory:")
        migration = REPO_ROOT / "backend" / "app" / "db" / "migrations" / "0001_initial.sql"
        connection.executescript(migration.read_text(encoding="utf-8"))
        return connection


if __name__ == "__main__":
    unittest.main()
