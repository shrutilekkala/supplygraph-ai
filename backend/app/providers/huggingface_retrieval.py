from dataclasses import dataclass
from sentence_transformers import SentenceTransformer,util

MODEL_ID="sentence-transformers/all-MiniLM-L6-v2"
MODEL_REVISION="1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
COMPARISON_MODELS={
    MODEL_ID:MODEL_REVISION,
    "sentence-transformers/paraphrase-MiniLM-L3-v2":"4ca70771034acceecb2e72475f72050fcdde4ddc",
}

@dataclass(frozen=True)
class RetrievalHit:
    text:str; score:float

class PolicyRetriever:
    def __init__(self,documents:list[str],model_id:str=MODEL_ID,revision:str|None=MODEL_REVISION):
        self.model=SentenceTransformer(model_id,revision=revision,device="cpu")
        self.documents=documents;self.embeddings=self.model.encode(documents,convert_to_tensor=True,normalize_embeddings=True)
    def search(self,query:str,limit:int=2)->list[RetrievalHit]:
        query_vector=self.model.encode(query,convert_to_tensor=True,normalize_embeddings=True)
        scores=util.cos_sim(query_vector,self.embeddings)[0]
        ranked=scores.argsort(descending=True)[:limit].tolist()
        return [RetrievalHit(self.documents[index],float(scores[index])) for index in ranked]
