from typing import Literal,Protocol
from pydantic import BaseModel,ConfigDict,Field

class SupplierCommitment(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    po_id:str=Field(pattern=r"^PO-\d+$")
    committed_quantity:int=Field(gt=0)
    ordered_quantity:int=Field(gt=0)
    delivery_date:str=Field(pattern=r"^\d{4}-\d{2}-\d{2}$")

class Usage(BaseModel):
    input_tokens:int|None=None; output_tokens:int|None=None; cost_usd:float|None=None

class ExtractionResult(BaseModel):
    value:SupplierCommitment|None; provider:str; model_id:str; status:Literal["ok","invalid","unavailable"]
    elapsed_ms:float; usage:Usage=Usage(); response_id:str|None=None; error:str|None=None

class ProviderConfig(BaseModel):
    model_id:str; timeout_seconds:float=20; max_output_tokens:int=300; max_retries:int=2

class ExtractionProvider(Protocol):
    def extract(self,text:str,config:ProviderConfig)->ExtractionResult:...
