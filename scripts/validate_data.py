from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "backend"))
from app.domain.fixture import canonical_fixture_hash, load_and_validate_fixture, load_and_validate_supplier_event


def main() -> None:
    parsed = load_and_validate_fixture(REPO_ROOT / "data" / "fixtures" / "demo_network.json")
    event = load_and_validate_supplier_event(REPO_ROOT / "data" / "fixtures" / "supplier_event.json")
    print(f"valid synthetic fixture: {canonical_fixture_hash(parsed)}")
    print(f"valid untrusted supplier event fixture: {event.event_id}")


if __name__ == "__main__":
    main()
