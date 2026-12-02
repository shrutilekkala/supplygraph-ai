import hashlib,json,time
from pathlib import Path
from ..providers.models import ExtractionResult

def record(path:Path,task:str,prompt:str,result:ExtractionResult)->None:
    event={"timestamp":time.time(),"task":task,"prompt_sha256":hashlib.sha256(prompt.encode()).hexdigest(),"provider":result.provider,"model_id":result.model_id,"status":result.status,"elapsed_ms":result.elapsed_ms,"usage":result.usage.model_dump(),"response_id":result.response_id,"error":result.error}
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("a",encoding="utf-8") as stream:stream.write(json.dumps(event,sort_keys=True)+"\n")
