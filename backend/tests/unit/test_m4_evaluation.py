import json
from pathlib import Path
from app.providers import OfflineReplayProvider,ProviderConfig

ROOT=Path(__file__).resolve().parents[3]
def test_golden_extraction_dataset_has_twenty_hand_checked_cases():
    cases=[json.loads(x) for x in (ROOT/"evals"/"m4_supplier_extraction.jsonl").read_text().splitlines()];assert len(cases)>=20;assert len({x["id"] for x in cases})==len(cases)
    provider=OfflineReplayProvider()
    for case in cases:
        result=provider.extract(case["text"],ProviderConfig(model_id="fixture-regex-v1"));assert (result.status=="ok")==case["valid"]
