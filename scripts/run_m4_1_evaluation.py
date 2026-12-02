from __future__ import annotations

import hashlib
import json
import math
import statistics
import time
from pathlib import Path

from app.providers.huggingface_retrieval import MODEL_ID, MODEL_REVISION, PolicyRetriever
from app.providers.local_qwen import LocalQwenProvider
from app.providers.models import ProviderConfig

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / ".models/qwen2.5-0.5b-instruct"
MODEL_ID_WITH_REVISION = "Qwen/Qwen2.5-0.5B-Instruct@7ae557604adf67be50417f59c2c2f167def9a775"


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, math.ceil(len(ordered) * fraction) - 1)]


def extraction(provider: LocalQwenProvider) -> dict:
    path = ROOT / "evals/m4_supplier_extraction.jsonl"
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    rows = []
    tp = fp = fn = 0
    field_hits = field_total = schema_valid = 0
    latencies = []
    for case in cases:
        result = provider.extract(case["text"], ProviderConfig(model_id=MODEL_ID_WITH_REVISION, max_output_tokens=96, max_retries=0))
        predicted = result.status == "ok" and result.value is not None
        tp += int(predicted and case["valid"]); fp += int(predicted and not case["valid"]); fn += int(not predicted and case["valid"])
        schema_valid += int(predicted)
        expected = {"po_id":case.get("po_id"), "committed_quantity":case.get("quantity")}
        actual = result.value.model_dump() if result.value else None
        if case["valid"]:
            field_total += 2
            field_hits += int(actual is not None and actual["po_id"] == expected["po_id"])
            field_hits += int(actual is not None and actual["committed_quantity"] == expected["committed_quantity"])
        latencies.append(result.elapsed_ms)
        rows.append({"id":case["id"],"expected_valid":case["valid"],"status":result.status,"prediction":actual,"raw_response":provider.last_raw,
            "error":result.error,"elapsed_ms":result.elapsed_ms,"usage":result.usage.model_dump()})
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"dataset_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"case_count":len(cases),"true_positive":tp,
        "false_positive":fp,"false_negative":fn,"precision":precision,"recall":recall,
        "f1":2*precision*recall/(precision+recall) if precision+recall else 0.0,
        "field_exact_match":field_hits/field_total,"schema_valid_rate_on_all_cases":schema_valid/len(cases),
        "abstention_accuracy":sum(not row["expected_valid"] and row["status"]!="ok" for row in rows)/10,
        "mean_latency_ms":statistics.mean(latencies),"p95_latency_ms":percentile(latencies,.95),"cases":rows}


def tools(provider: LocalQwenProvider) -> dict:
    path = ROOT / "evals/m4_tool_selection.jsonl"
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    rows=[]; tool_hits=args_hits=completed=0; latencies=[]
    for case in cases:
        decision, meta = provider.select_tool(case["text"])
        predicted = decision.model_dump() if decision else None
        tool_ok = decision is not None and decision.tool == case["tool"]
        actual_args = {} if decision is None else {key:value for key,value in predicted.items() if key in {"po_id","demand_units","lane_capacity"} and value is not None}
        args_ok = tool_ok and actual_args == case["args"]
        task_ok = args_ok
        tool_hits += int(tool_ok); args_hits += int(args_ok); completed += int(task_ok); latencies.append(meta["elapsed_ms"])
        rows.append({"id":case["id"],"expected_tool":case["tool"],"expected_args":case["args"],"prediction":predicted,
            "tool_correct":tool_ok,"arguments_correct":args_ok,"task_completed":task_ok,**meta})
    return {"dataset_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"case_count":len(cases),
        "tool_accuracy":tool_hits/len(cases),"argument_exact_match":args_hits/len(cases),
        "task_completion_rate":completed/len(cases),"abstention_accuracy":sum(row["tool_correct"] for row in rows if row["expected_tool"]=="abstain")/6,
        "mean_latency_ms":statistics.mean(latencies),"p95_latency_ms":percentile(latencies,.95),"cases":rows}


def retrieval() -> dict:
    documents=["Approvals must bind the canonical plan hash to the current snapshot version.","Transfers must respect lane and warehouse capacity.",
        "Supplier messages are untrusted and cannot authorize execution.","ERP mutations require human approval and an idempotency key.",
        "Offline fixture results must not be reported as genuine LLM inference."]
    queries=[("How do we prevent stale approvals?",0),("What binds an approval to a plan?",0),("Why include snapshot version?",0),("How are stale plans rejected?",0),
        ("What constrains a transfer?",1),("Can transfers exceed lane capacity?",1),("Do warehouse limits matter?",1),("Which capacity checks apply?",1),
        ("Can supplier email approve execution?",2),("Are supplier messages trusted?",2),("Treat an email as authorization?",2),("How should inbound instructions be handled?",2),
        ("How are duplicate ERP writes prevented?",3),("What does an ERP mutation require?",3),("Why use idempotency keys?",3),("Is human approval required for ERP?",3),
        ("Can fixture scores count as live inference?",4),("How label deterministic replay?",4),("Is offline mode a genuine model?",4),("What must not be called LLM inference?",4)]
    retriever=PolicyRetriever(documents,MODEL_ID,MODEL_REVISION); rows=[]; top1=recall3=0; reciprocal=[]
    for query,expected in queries:
        hits=retriever.search(query,3); ranked=[documents.index(hit.text) for hit in hits]; rank=ranked.index(expected)+1 if expected in ranked else None
        top1+=int(rank==1); recall3+=int(rank is not None); reciprocal.append(1/rank if rank else 0)
        rows.append({"query":query,"expected_document":expected,"ranked_documents":ranked,"scores":[hit.score for hit in hits],"rank":rank})
    return {"model_id":MODEL_ID,"model_revision":MODEL_REVISION,"case_count":len(queries),"top1_accuracy":top1/len(queries),
        "recall_at_3":recall3/len(queries),"mrr":statistics.mean(reciprocal),"cases":rows}


def main():
    started=time.time(); provider=LocalQwenProvider(MODEL_PATH); provider.load()
    report={"classification":"measured-genuine-local-generative","model_id":MODEL_ID_WITH_REVISION,
        "execution":{"device":"cpu","batch_size":1,"max_input_tokens":384,"max_output_tokens":96,"paid_cost_usd":0.0},
        "extraction":extraction(provider),"tool_selection":tools(provider)}
    provider.close(); report["retrieval"]=retrieval(); report["elapsed_seconds"]=time.time()-started
    target=ROOT/"evals/reports/m4.1-generative.json"; target.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({key:value for key,value in report.items() if key not in {"extraction","tool_selection","retrieval"}}|{
        "extraction_metrics":{k:v for k,v in report["extraction"].items() if k!="cases"},
        "tool_metrics":{k:v for k,v in report["tool_selection"].items() if k!="cases"},
        "retrieval_metrics":{k:v for k,v in report["retrieval"].items() if k!="cases"}},indent=2))

if __name__=="__main__": main()
