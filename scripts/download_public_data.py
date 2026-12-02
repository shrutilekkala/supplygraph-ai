import argparse,hashlib,json,urllib.parse,urllib.request
from datetime import datetime,timezone
from pathlib import Path

REPO=Path(__file__).resolve().parents[1]; DATASET="Dingdong-Inc/FreshRetailNet-50K"

def main():
    p=argparse.ArgumentParser(); p.add_argument("--rows",type=int,default=100); p.add_argument("--allow-network",action="store_true"); a=p.parse_args()
    if not a.allow_network: raise SystemExit("network disabled; pass --allow-network explicitly")
    if not 1<=a.rows<=100: raise SystemExit("rows must be 1..100")
    query=urllib.parse.urlencode({"dataset":DATASET,"config":"default","split":"train","offset":0,"length":a.rows})
    req=urllib.request.Request("https://datasets-server.huggingface.co/rows?"+query,headers={"User-Agent":"SupplyGraph-AI-portfolio/0.1"})
    with urllib.request.urlopen(req,timeout=60) as response: payload=json.load(response)
    rows=[item["row"] for item in payload["rows"]]; out=REPO/"data"/"raw"/"freshretailnet_train_first100.json"; out.parent.mkdir(parents=True,exist_ok=True)
    encoded=json.dumps(rows,sort_keys=True,separators=(",",":")).encode(); out.write_bytes(encoded)
    manifest={"dataset":DATASET,"split":"train","retrieved_at":datetime.now(timezone.utc).isoformat(),"rows":len(rows),"sha256":hashlib.sha256(encoded).hexdigest(),"license":"CC BY 4.0","source":"Hugging Face datasets-server rows API","classification":"real public normalized retail observations"}
    (out.parent/"freshretailnet_manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print(json.dumps(manifest,indent=2))

if __name__=="__main__": main()
