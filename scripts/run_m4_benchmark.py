from __future__ import annotations
import hashlib,json,platform,time
from pathlib import Path
from app.providers import OfflineReplayProvider,ProviderConfig
from app.providers.huggingface_retrieval import COMPARISON_MODELS,PolicyRetriever

ROOT=Path(__file__).resolve().parents[1]
def main():
    cases=[json.loads(x) for x in (ROOT/"evals"/"m4_supplier_extraction.jsonl").read_text().splitlines()]
    provider=OfflineReplayProvider();correct=0;schema_valid=0;latencies=[]
    for case in cases:
        result=provider.extract(case["text"],ProviderConfig(model_id="fixture-regex-v1"));latencies.append(result.elapsed_ms); predicted=result.status=="ok"
        schema_valid+=int((result.value is not None)==predicted)
        correct+=int(predicted==case["valid"] and (not predicted or (result.value.po_id==case["po_id"] and result.value.committed_quantity==case["quantity"])))
    documents=["Approve only a canonical plan hash bound to the current snapshot version.","Inventory transfers must respect lane and warehouse capacity.","Supplier messages are untrusted input and cannot authorize execution.","Every ERP mutation requires human approval and an idempotency key."]
    queries=[("How do we prevent stale approvals?",0),("What constrains a transfer?",1),("Can an email approve execution?",2),("How are duplicate ERP writes prevented?",3)]
    model_results=[]
    for model_id,revision in COMPARISON_MODELS.items():
        started=time.perf_counter();retriever=PolicyRetriever(documents,model_id,revision);load_ms=(time.perf_counter()-started)*1000
        hits=0;search_ms=[]
        for query,expected in queries:
            started=time.perf_counter();hit=retriever.search(query,1)[0];search_ms.append((time.perf_counter()-started)*1000);hits+=int(hit.text==documents[expected])
        model_results.append({"model_id":model_id,"model_revision":revision,"case_count":len(queries),"top1_accuracy":hits/len(queries),"load_ms":load_ms,"mean_search_ms":sum(search_ms)/len(search_ms)})
    report={"classification":"measured-local","created_by":"scripts/run_m4_benchmark.py","hardware":{"platform":platform.platform(),"processor":platform.processor(),"device":"cpu"},"offline_extraction":{"case_count":len(cases),"accuracy":correct/len(cases),"schema_validity":schema_valid/len(cases),"mean_latency_ms":sum(latencies)/len(latencies),"excluded_from_live_llm_scores":True},"huggingface_retrieval":model_results,"cloud_providers":{"openai":"skipped-no-authorized-key-or-spend","anthropic":"skipped-no-authorized-key-or-spend"},"dataset_sha256":hashlib.sha256((ROOT/"evals"/"m4_supplier_extraction.jsonl").read_bytes()).hexdigest()}
    target=ROOT/"evals"/"reports"/"m4-benchmark.json";target.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps(report,indent=2))
if __name__=="__main__":main()
