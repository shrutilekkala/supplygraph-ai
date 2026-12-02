import re,time
from .models import ExtractionResult,ProviderConfig,SupplierCommitment

class OfflineReplayProvider:
    """Deterministic replay only; never counted as genuine LLM inference."""
    def extract(self,text:str,config:ProviderConfig)->ExtractionResult:
        started=time.perf_counter(); match=re.search(r"(PO-\d+):\s*([\d,]+)\s+of\s+([\d,]+).*?(\d{4}-\d{2}-\d{2})",text)
        if not match:return ExtractionResult(value=None,provider="offline-replay",model_id=config.model_id,status="invalid",elapsed_ms=(time.perf_counter()-started)*1000,error="unsupported replay format")
        value=SupplierCommitment(po_id=match[1],committed_quantity=int(match[2].replace(',','')),ordered_quantity=int(match[3].replace(',','')),delivery_date=match[4])
        return ExtractionResult(value=value,provider="offline-replay",model_id=config.model_id,status="ok",elapsed_ms=(time.perf_counter()-started)*1000)
