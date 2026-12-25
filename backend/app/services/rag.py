from pathlib import Path
from pypdf import PdfReader
from docx import Document
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import hashlib,re,json,datetime

class HybridRAG:
    def __init__(self,root='rag_corpus'):
        self.root=Path(root); self.root.mkdir(parents=True,exist_ok=True); self.docs=[]; self.vectorizer=None; self.matrix=None
    def read_file(self,path):
        if path.suffix.lower()=='.pdf': return '\n'.join((p.extract_text() or '') for p in PdfReader(str(path)).pages)
        if path.suffix.lower()=='.docx': return '\n'.join(p.text for p in Document(str(path)).paragraphs)
        return path.read_text(errors='ignore')
    def chunk(self,text,size=900,overlap=150):
        text=re.sub(r'\s+',' ',text).strip(); out=[]; i=0
        while i<len(text):
            c=text[i:i+size]
            if len(c)>80: out.append(c)
            i += size-overlap
        return out
    def add_document(self,text,metadata=None,doc_id=None):
        if not text.strip(): return 0
        metadata=metadata or {}; doc_id=doc_id or hashlib.sha256(text.encode()).hexdigest()[:20]
        self.docs=[d for d in self.docs if d.get('doc_id')!=doc_id]
        now=datetime.datetime.now(datetime.timezone.utc).isoformat()
        for i,c in enumerate(self.chunk(text)):
            self.docs.append({'doc_id':doc_id,'chunk_id':i,'text':c,'metadata':{**metadata,'ingested_at':now}})
        self._fit(); self._persist(); return len(self.chunk(text))
    def ingest_dir(self):
        count=0
        for p in self.root.rglob('*'):
            if p.is_file() and p.suffix.lower() in {'.pdf','.txt','.md','.docx'} and p.name!='index.json': count += self.add_document(self.read_file(p),{'source':str(p),'source_type':'local_document'})
        return count
    def _fit(self):
        if not self.docs: self.vectorizer=self.matrix=None; return
        self.vectorizer=TfidfVectorizer(stop_words='english',ngram_range=(1,2),max_features=30000); self.matrix=self.vectorizer.fit_transform([d['text'] for d in self.docs])
    def search(self,query,k=8,filters=None):
        if not self.docs: return []
        if self.matrix is None: self._fit()
        scores=cosine_similarity(self.vectorizer.transform([query]),self.matrix)[0]
        out=[]
        for i in sorted(range(len(scores)),key=lambda x:scores[x],reverse=True):
            d=self.docs[i]
            if filters and any(v and d['metadata'].get(k2)!=v for k2,v in filters.items()): continue
            if scores[i]<=0: continue
            out.append({**d,'score':round(float(scores[i]),4)})
            if len(out)>=k: break
        return out
    def _persist(self): (self.root/'index.json').write_text(json.dumps(self.docs,ensure_ascii=False),encoding='utf-8')
    def load(self):
        p=self.root/'index.json'
        if p.exists():
            try:self.docs=json.loads(p.read_text(encoding='utf-8')); self._fit()
            except Exception:self.docs=[]
rag=HybridRAG(); rag.load()
