from pathlib import Path
from app.providers import OfflineReplayProvider,ProviderConfig
from app.providers.openai_provider import OpenAIProvider
from app.providers.anthropic_provider import AnthropicProvider
from app.telemetry.local import record
from app.providers.router import ExecutionMode,extract
from app.providers.local_qwen import LocalQwenProvider,ToolDecision

TEXT="PO-1042: 600 of 1,000 units will arrive on 2026-12-08"
def test_offline_replay_is_typed_and_explicit(tmp_path:Path):
    result=OfflineReplayProvider().extract(TEXT,ProviderConfig(model_id="fixture-v1"));assert result.status=="ok";assert result.value.committed_quantity==600;assert result.provider=="offline-replay"
    path=tmp_path/"trace.jsonl";record(path,"extract",TEXT,result);assert "prompt_sha256" in path.read_text();assert TEXT not in path.read_text()
def test_cloud_providers_fail_closed_without_keys(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY",raising=False);monkeypatch.delenv("ANTHROPIC_API_KEY",raising=False)
    assert OpenAIProvider().extract(TEXT,ProviderConfig(model_id="configured-openai-model")).status=="unavailable"
    assert AnthropicProvider().extract(TEXT,ProviderConfig(model_id="configured-anthropic-model")).status=="unavailable"
    assert extract(ExecutionMode.OPENAI,TEXT,ProviderConfig(model_id="configured-openai-model")).provider=="openai"

def test_local_qwen_json_parser_and_tool_bounds():
    parsed=LocalQwenProvider._json_object('```json\n{"po_id":"PO-1042"}\n```')
    assert parsed=={"po_id":"PO-1042"}
    assert ToolDecision(tool="get_purchase_order",po_id="PO-1042",reason=None).validate_bounds().po_id=="PO-1042"
    assert ToolDecision(tool="optimize_transfer",demand_units=90,lane_capacity=50,reason=None).validate_bounds().lane_capacity==50

def test_local_qwen_tool_allowlist_rejects_out_of_bounds():
    import pytest
    with pytest.raises(ValueError):ToolDecision(tool="optimize_transfer",demand_units=500,lane_capacity=50,reason=None).validate_bounds()
