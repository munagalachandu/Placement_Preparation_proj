from pathlib import Path
from pypdf import PdfReader
from docx import Document
from app.services.llm import llm

def extract_text(path):
    p=Path(path)
    if p.suffix.lower()=='.pdf': return '\n'.join((x.extract_text() or '') for x in PdfReader(str(p)).pages)
    if p.suffix.lower()=='.docx': return '\n'.join(x.text for x in Document(str(p)).paragraphs)
    return p.read_text(errors='ignore')

async def parse_resume(text):
    prompt=f'''Extract structured facts from this resume. Return JSON with keys summary, skills (array), projects (array of objects name,description,skills), internships (company,role,skills), certifications (name,issuer), achievements (title,description), education (institution,degree,branch,year,cgpa). Do not invent facts. Resume:\n{text[:30000]}'''
    fallback={'summary':'','skills':[],'projects':[],'internships':[],'certifications':[],'achievements':[],'education':[]}
    data=await llm.json(prompt,fallback,process='resume-parsing')
    if not isinstance(data,dict): data=fallback
    known=['Python','Java','JavaScript','TypeScript','SQL','MySQL','MongoDB','React','Node.js','FastAPI','Machine Learning','Deep Learning','NLP','TensorFlow','PyTorch','Docker','Kubernetes','Git','Data Structures','Algorithms','REST APIs','Linux','AWS','C++','HTML','CSS','Flask']
    low=text.lower(); existing={str(x).lower() for x in data.get('skills',[])}
    for s in known:
        if s.lower() in low and s.lower() not in existing: data.setdefault('skills',[]).append(s)
    return data
