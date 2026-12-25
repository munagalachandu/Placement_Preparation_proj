from app.services.llm import llm
COMMON=['Python','Java','JavaScript','TypeScript','SQL','MySQL','MongoDB','React','Node.js','FastAPI','Machine Learning','Deep Learning','NLP','TensorFlow','PyTorch','AWS','Docker','Kubernetes','Git','Data Structures','Algorithms','REST APIs','Linux','C++','Problem Solving','System Design','Testing']
async def extract_requirements(jd_text,company,role):
    low=(jd_text or '').lower(); fallback=[{'skill':s,'importance':1.0} for s in COMMON if s.lower() in low]
    if not fallback:fallback=[{'skill':'Python','importance':.8},{'skill':'Data Structures','importance':.8},{'skill':'Problem Solving','importance':.7}]
    prompt=f'''Extract all important technical and role skills from this job description. Normalize synonyms (e.g. JS -> JavaScript). Return only JSON array [{{"skill":"Python","importance":0.9}}]. Company={company}; Role={role}. JD:\n{jd_text[:16000]}'''
    result=await llm.json(prompt,fallback)
    return result if isinstance(result,list) and result else fallback
