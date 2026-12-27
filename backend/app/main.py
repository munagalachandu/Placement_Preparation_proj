from datetime import datetime,timezone
from pathlib import Path
from bson import ObjectId
from fastapi import FastAPI,HTTPException,Depends,UploadFile,File
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.services.mongo import mongo
from app.services.auth import register,login,current_user
from app.services.scoring import calculate_scores
from app.services.neo4j_service import neo4j
from app.services.llm import llm
from app.services.rag import rag
from app.services.integrations import github,leetcode,fetch_url,search_public_web
from app.services.resume import extract_text,parse_resume
from app.agents.orchestrator import analyze_target,generate_roadmap
from app.models.schemas import *
import hashlib, json, shutil

app=FastAPI(title='DSCE Placement Intelligence API',version='4.0')
app.add_middleware(CORSMiddleware,allow_origins=[x.strip() for x in settings.cors_origins.split(',')],allow_credentials=True,allow_methods=['*'],allow_headers=['*'])

def clean(d):
    if not d:return d
    d=dict(d);d.pop('password_hash',None)
    if '_id' in d:d['_id']=str(d['_id'])
    return d

@app.on_event('startup')
async def startup():
    await mongo.initialize()
    # Index local RAG corpus and bundled historical placement CSVs once.
    rag.ingest_dir()
    data_dir=Path(__file__).resolve().parent/'data'
    for p in data_dir.glob('*.csv'):
        try: rag.add_document(p.read_text(errors='ignore'),{'source':p.name,'source_type':'historical_placement'})
        except Exception: pass

@app.on_event('shutdown')
async def shutdown(): await mongo.close();neo4j.close()

async def get_scores(uid):
    profile=await mongo.profiles().find_one({'user_id':uid}) or {};ev=[];excluded=profile.get('excluded_skills',[])
    async for x in mongo.evidence().find({'user_id':uid}):ev.append(x)
    from app.services.scoring import canonical_skill
    existing={(canonical_skill(x.get('skill','')).lower(),str(x.get('source_type','')).lower()) for x in ev}
    for s in profile.get('skills',[]):
        key=(canonical_skill(s).lower(),'resume')
        if key not in existing:ev.append({'skill':canonical_skill(s),'source_type':'resume','value':3,'verified':False})
    for p in profile.get('projects',[]):
        for s in p.get('skills',[]):
            key=(canonical_skill(s).lower(),'project')
            if key not in existing:ev.append({'skill':canonical_skill(s),'source_type':'project','value':4,'verified':False})
    for x in profile.get('internships',[]):
        for s in x.get('skills',[]):
            key=(canonical_skill(s).lower(),'internship')
            if key not in existing:ev.append({'skill':canonical_skill(s),'source_type':'internship','value':4,'verified':True})
    return calculate_scores(ev, excluded)


async def known_topics(uid):
    profile=await mongo.profiles().find_one({'user_id':uid}) or {}
    return profile.get('known_topics') or {}
async def profile_context(uid):
    profile=await mongo.profiles().find_one({'user_id':uid}) or {}
    parts=[]
    if profile.get('skills'):parts.append('Skills: '+', '.join(map(str,profile['skills'][:40])))
    for proj in profile.get('projects',[])[:8]:
        parts.append(f"Project {proj.get('name','')}: {str(proj.get('description',''))[:200]} skills={proj.get('skills',[])}")
    for exp in profile.get('internships',[])[:5]:
        parts.append(f"Experience {exp.get('role','')} at {exp.get('company','')}: {str(exp.get('description',''))[:200]} skills={exp.get('skills',[])}")
    if profile.get('known_topics'):parts.append('Topics already known (include as revision/brush-up, not as new learning): '+str(profile['known_topics'])[:800])
    if profile.get('summary'):parts.append('Summary: '+str(profile['summary'])[:500])
    return '\n'.join(parts)

@app.get('/api/health')
async def health():
    ok=False
    try:ok=await mongo.ping()
    except Exception:pass
    return {'status':'ok','mongodb':ok,'llm':llm.status(),'rag_documents':len(rag.docs),'neo4j':bool(neo4j.driver)}

@app.post('/api/auth/register')
async def auth_register(req:RegisterRequest):
    uid=await register(req.email,req.password,req.name);await mongo.profiles().insert_one({'user_id':uid,'name':req.name,'skills':[],'excluded_skills':[],'projects':[],'internships':[],'certifications':[],'achievements':[],'created_at':datetime.now(timezone.utc)});return {'message':'Account created'}
@app.post('/api/auth/login')
async def auth_login(req:LoginRequest):return {'access_token':await login(req.email,req.password),'token_type':'bearer'}
@app.get('/api/me')
async def me(user=Depends(current_user)):return user
@app.get('/api/profile')
async def get_profile(user=Depends(current_user)):return clean(await mongo.profiles().find_one({'user_id':user['id']}) or {'user_id':user['id'],'name':user['name'],'skills':[]})
@app.put('/api/profile')
async def save_profile(req:ProfileRequest,user=Depends(current_user)):
    data=req.model_dump()
    data.update({'user_id':user['id'],'updated_at':datetime.now(timezone.utc)})
    # Normalize/dedupe skill names so edits do not create variants such as
    # Nodejs/Node.js or PowerBI/Power BI in the competency graph.
    from app.services.scoring import canonical_skill
    data['skills']=sorted({canonical_skill(x) for x in data.get('skills',[]) if str(x).strip()})
    data['excluded_skills']=sorted({canonical_skill(x) for x in data.get('excluded_skills',[]) if str(x).strip()})
    await mongo.profiles().update_one({'user_id':user['id']},{'$set':data},upsert=True)

    # Rebuild profile-derived project/internship evidence after an edit. This
    # keeps the knowledge layer aligned with what the student actually entered.
    await mongo.evidence().delete_many({'user_id':user['id'],'source_type':{'$in':['project','internship']}})
    now=datetime.now(timezone.utc)
    for idx,p in enumerate(data.get('projects',[])):
        for skill in p.get('skills',[]) or []:
            await mongo.evidence().insert_one({'user_id':user['id'],'skill':canonical_skill(skill),'source_type':'project','source_id':p.get('name') or p.get('title') or f'project-{idx+1}','value':4,'verified':False,'description':p.get('description',''),'created_at':now})
    for idx,x in enumerate(data.get('internships',[])):
        for skill in x.get('skills',[]) or []:
            await mongo.evidence().insert_one({'user_id':user['id'],'skill':canonical_skill(skill),'source_type':'internship','source_id':x.get('company') or x.get('role') or f'internship-{idx+1}','value':4,'verified':True,'description':x.get('description',''),'created_at':now})
    return {**data,'knowledge_updated':True}
@app.put('/api/profile/known-topics')
async def save_known_topics(req:dict,user=Depends(current_user)):
    known=req.get('known_topics') or {}
    cleaned={str(k):sorted({str(t).strip() for t in v if str(t).strip()}) for k,v in known.items() if isinstance(v,list)}
    cleaned={k:v for k,v in cleaned.items() if v}
    await mongo.profiles().update_one({'user_id':user['id']},{'$set':{'known_topics':cleaned,'updated_at':datetime.now(timezone.utc)}},upsert=True)
    return {'known_topics':cleaned}
@app.delete('/api/profile/skills/{skill}')
async def remove_skill(skill:str,user=Depends(current_user)):
    p=await mongo.profiles().find_one({'user_id':user['id']}) or {}
    excluded=set(p.get('excluded_skills',[]))
    excluded.add(skill.strip())
    await mongo.profiles().update_one({'user_id':user['id']},{'$set':{'excluded_skills':sorted(excluded),'updated_at':datetime.now(timezone.utc)}})
    return {'message':'Skill removed from active competency profile','skill':skill}

@app.post('/api/profile/evidence')
async def add_evidence(req:EvidenceRequest,user=Depends(current_user)):
    data=req.model_dump();data.update({'user_id':user['id'],'created_at':datetime.now(timezone.utc)});await mongo.evidence().insert_one(data);return {'message':'Evidence added'}

@app.get('/api/dashboard')
async def dashboard(user=Depends(current_user)):
    scores=await get_scores(user['id']);roadmaps=[]
    async for r in mongo.roadmaps().find({'user_id':user['id']}).sort('created_at',-1).limit(10):roadmaps.append(clean(r))
    integrations=[]
    async for x in mongo.integrations().find({'user_id':user['id']}).sort('updated_at',-1):integrations.append(clean(x))
    return {'scores':scores,'roadmaps':roadmaps,'integrations':integrations}
@app.get('/api/profile/graph')
async def profile_graph(user=Depends(current_user)):
    # Detailed competency graph: Student -> Skill -> Evidence (source).
    # Evidence comes from the evidence collection, topped up with
    # profile-derived resume/project/internship evidence (same rules as
    # get_scores) so every scored skill shows where it came from.
    from app.services.scoring import canonical_skill
    p=await mongo.profiles().find_one({'user_id':user['id']}) or {}
    scores=await get_scores(user['id'])
    ev=[]
    async for x in mongo.evidence().find({'user_id':user['id']}):ev.append(x)
    seen={(canonical_skill(x.get('skill','')).lower(),str(x.get('source_type','')).lower(),str(x.get('source_id','')).lower()) for x in ev}
    def add(skill,source_type,source_id,value,verified,description=''):
        key=(canonical_skill(skill).lower(),source_type,str(source_id).lower())
        if key not in seen:
            seen.add(key);ev.append({'skill':canonical_skill(skill),'source_type':source_type,'source_id':source_id,'value':value,'verified':verified,'description':description})
    for s in p.get('skills',[]):add(s,'resume','Resume',3,False,'Listed on resume / profile')
    for proj in p.get('projects',[]):
        for s in proj.get('skills',[]) or []:add(s,'project',proj.get('name') or proj.get('title') or 'Project',4,False,proj.get('description',''))
    for x in p.get('internships',[]):
        for s in x.get('skills',[]) or []:add(s,'internship',x.get('company') or x.get('role') or 'Internship',4,True,x.get('description',''))
    nodes=[{'id':'root','label':'Student','kind':'student','name':p.get('name',user['name'])}];edges=[]
    skill_ids={}
    for i,(s,v) in enumerate(scores.items()):
        sid=f'skill-{i}';skill_ids[s.lower()]=sid
        nodes.append({'id':sid,'label':'Skill','kind':'skill','name':s,'rating':v['rating'],'confidence':v['confidence'],'proof_count':v['proof_count'],'sources':v['sources']})
        edges.append({'source':'root','target':sid,'label':'HAS_SKILL'})
    j=0
    for x in ev:
        skill=canonical_skill(x.get('skill',''));sid=skill_ids.get(skill.lower())
        if not sid:continue
        eid=f'evidence-{j}';j+=1
        nodes.append({'id':eid,'label':'Evidence','kind':'evidence','name':str(x.get('source_id') or x.get('source_type') or 'Evidence'),'skill':skill,'source_type':str(x.get('source_type','')).lower(),'description':x.get('description',''),'value':x.get('value',3),'verified':bool(x.get('verified'))})
        edges.append({'source':sid,'target':eid,'label':'SUPPORTED_BY'})
    return {'nodes':nodes,'edges':edges}

@app.post('/api/resume/parse')
async def parse_resume_upload(file:UploadFile=File(...),user=Depends(current_user)):
    data=await file.read();
    if len(data)>settings.max_upload_mb*1024*1024:raise HTTPException(413,'File is too large')
    ext=Path(file.filename or '').suffix.lower()
    if ext not in {'.pdf','.docx','.txt'}:raise HTTPException(400,'Upload PDF, DOCX or TXT')
    upload_dir=Path(settings.upload_dir);upload_dir.mkdir(exist_ok=True);path=upload_dir/f'{user["id"]}_{hashlib.sha256(data).hexdigest()[:16]}{ext}';path.write_bytes(data)
    text=extract_text(path);parsed=await parse_resume(text)
    await mongo.documents().insert_one({'user_id':user['id'],'filename':file.filename,'sha256':hashlib.sha256(data).hexdigest(),'size':len(data),'kind':'resume','created_at':datetime.now(timezone.utc),'parsed':parsed})
    # Merge resume facts into persistent profile and evidence.
    p=await mongo.profiles().find_one({'user_id':user['id']}) or {};merged={**p};merged['skills']=sorted(set((p.get('skills') or [])+parsed.get('skills',[])));merged['projects']=(p.get('projects') or [])+parsed.get('projects',[]);merged['internships']=(p.get('internships') or [])+parsed.get('internships',[]);merged['certifications']=(p.get('certifications') or [])+parsed.get('certifications',[]);merged['achievements']=(p.get('achievements') or [])+parsed.get('achievements',[]);merged.pop('_id',None);await mongo.profiles().update_one({'user_id':user['id']},{'$set':merged},upsert=True)
    for s in parsed.get('skills',[]):await mongo.evidence().insert_one({'user_id':user['id'],'skill':s,'source_type':'resume','source_id':file.filename,'value':3,'verified':False,'description':'Extracted from uploaded resume','created_at':datetime.now(timezone.utc)})
    rag.add_document(text,{'source':file.filename,'source_type':'resume','user_id':user['id']},f'{user["id"]}-{hashlib.sha256(data).hexdigest()[:16]}')
    return {'parsed':parsed,'message':'Resume parsed, profile updated and added to RAG'}

@app.post('/api/roadmap/jd/parse')
async def parse_jd_upload(file:UploadFile=File(...),user=Depends(current_user)):
    data=await file.read()
    if len(data)>settings.max_upload_mb*1024*1024: raise HTTPException(413,'File is too large')
    ext=Path(file.filename or '').suffix.lower()
    if ext not in {'.pdf','.docx','.txt'}: raise HTTPException(400,'Upload PDF, DOCX or TXT')
    upload_dir=Path(settings.upload_dir);upload_dir.mkdir(exist_ok=True)
    sha=hashlib.sha256(data).hexdigest()
    path=upload_dir/f'jd_{user["id"]}_{sha[:16]}{ext}';path.write_bytes(data)
    text=extract_text(path)
    await mongo.documents().insert_one({'user_id':user['id'],'filename':file.filename,'sha256':sha,'size':len(data),'kind':'job_description','created_at':datetime.now(timezone.utc)})
    return {'filename':file.filename,'text':text[:50000],'message':'Job description extracted successfully'}

@app.post('/api/integrations/github/sync')
async def sync_github(user=Depends(current_user)):
    p=await mongo.profiles().find_one({'user_id':user['id']}) or {};url=p.get('github','')
    if not url:raise HTTPException(400,'Add your GitHub URL in Profile first')
    try:data=await github.sync(url)
    except Exception as e:raise HTTPException(400,str(e))
    await mongo.integrations().update_one({'user_id':user['id'],'provider':'github'},{'$set':{'user_id':user['id'],'provider':'github','data':data,'updated_at':datetime.now(timezone.utc)}},upsert=True)
    skills=set(p.get('skills',[]))
    for repo in data['repositories']:
        for lang in repo.get('languages',{}):
            skills.add(lang)
            await mongo.evidence().update_one({'user_id':user['id'],'source_type':'github','source_id':repo['name'],'skill':lang},{'$set':{'value':4,'verified':True,'description':repo.get('description',''),'updated_at':datetime.now(timezone.utc)}},upsert=True)
    await mongo.profiles().update_one({'user_id':user['id']},{'$set':{'skills':sorted(skills),'updated_at':datetime.now(timezone.utc)}})
    return data
@app.post('/api/integrations/leetcode/sync')
async def sync_leetcode(user=Depends(current_user)):
    p=await mongo.profiles().find_one({'user_id':user['id']}) or {};url=p.get('leetcode','')
    if not url:raise HTTPException(400,'Add your LeetCode URL in Profile first')
    try:data=await leetcode.sync(url)
    except Exception as e:raise HTTPException(400,str(e))
    await mongo.integrations().update_one({'user_id':user['id'],'provider':'leetcode'},{'$set':{'user_id':user['id'],'provider':'leetcode','data':data,'updated_at':datetime.now(timezone.utc)}},upsert=True)
    solved=sum(int(x.get('count',0)) for x in data.get('stats',[]));rating=data.get('contest',{}).get('rating')
    await mongo.evidence().update_one({'user_id':user['id'],'source_type':'leetcode','source_id':data['username'],'skill':'Data Structures'},{'$set':{'value':min(5,2+solved/250),'verified':True,'description':f'{solved} accepted problems','updated_at':datetime.now(timezone.utc)}},upsert=True)
    skills=set(p.get('skills',[]));skills.add('Data Structures')
    await mongo.profiles().update_one({'user_id':user['id']},{'$set':{'skills':sorted(skills),'updated_at':datetime.now(timezone.utc)}})
    return data

@app.post('/api/intelligence/collect')
async def collect_urls(req:URLCollectRequest,user=Depends(current_user)):
    results=[]
    urls=list(dict.fromkeys(req.urls))
    if not urls and (req.company or req.role):
        try:
            discovered=await search_public_web(f"{req.company} {req.role} interview experience PYQ company careers",limit=8)
            urls=[x['url'] for x in discovered]
        except Exception:
            urls=[]
    for url in urls[:20]:
        try:
            page=await fetch_url(url)
            source_type='interview_pyq' if any(k in url.lower() for k in ('interview','leetcode','geeksforgeeks','glassdoor','ambitionbox','hackerrank','codechef','stackoverflow')) else req.source_type
            meta={'company':req.company,'role':req.role,'source_type':source_type,'source_url':page['url'],'title':page['title'],'user_id':user['id']}
            chunks=rag.add_document(page['text'],meta);await mongo.rag_documents().insert_one({**meta,'chunks':chunks,'created_at':datetime.now(timezone.utc)})
            results.append({'url':page['url'],'title':page['title'],'chunks':chunks,'status':'indexed'})
        except Exception as e:results.append({'url':url,'status':'error','error':str(e)})
    return {'results':results}
@app.post('/api/rag/search')
async def rag_search(req:RAGSearchRequest,user=Depends(current_user)):
    filters={'user_id':user['id']} if req.source_type=='resume' else ({'source_type':req.source_type} if req.source_type else None)
    return {'results':rag.search(req.query,req.k,filters)}
@app.post('/api/neo4j/reason')
async def neo_reason(student_id:str,skill:str,user=Depends(current_user)):return neo4j.reasoning(student_id,skill)

@app.post('/api/roadmap/analyze')
async def roadmap_analyze(req:TargetRequest,user=Depends(current_user)):
    # The student does not need to supply interview/PYQ URLs. Discover public
    # company and interview-preparation sources automatically, then index them.
    urls=list(dict.fromkeys(req.company_urls + req.interview_urls))
    if req.company or req.role:
        try:
            discovered=await search_public_web(f"{req.company} {req.role} interview experience PYQ questions",limit=8)
            urls.extend([x['url'] for x in discovered])
        except Exception:
            pass
    for url in list(dict.fromkeys(urls))[:12]:
        try:
            page=await fetch_url(url)
            source_type='interview_pyq' if any(k in url.lower() for k in ('interview','leetcode','geeksforgeeks','glassdoor','ambitionbox','hackerrank','codechef','stackoverflow')) else 'company_web'
            meta={'company':req.company,'role':req.role,'source_type':source_type,'source_url':page['url'],'title':page['title'],'user_id':user['id']}
            chunks=rag.add_document(page['text'],meta)
            await mongo.rag_documents().insert_one({**meta,'chunks':chunks,'created_at':datetime.now(timezone.utc)})
        except Exception:
            pass
    scores=await get_scores(user['id']);return await analyze_target(req.model_dump(),scores)
@app.post('/api/roadmap/generate')
async def roadmap_generate(req:TargetRequest,user=Depends(current_user)):
    scores=await get_scores(user['id']);data=await generate_roadmap(req.model_dump(),scores,req.preferences,profile_context=await profile_context(user['id']),known_topics=await known_topics(user['id']));now=datetime.now(timezone.utc);doc={'user_id':user['id'],'company':req.company,'role':req.role,'location':req.location,'stipend_or_ctc':req.stipend_or_ctc,'jd_text':req.jd_text,'preferences':req.preferences,'assessment_answers':req.assessment_answers,'analysis':data,'version':1,'created_at':now};rid=await mongo.roadmaps().insert_one(doc);return {'roadmap_id':str(rid.inserted_id),**data}
@app.post('/api/roadmap/assessment')
async def submit_assessment(req:AssessmentSubmit,user=Depends(current_user)):
    try:r=await mongo.roadmaps().find_one({'_id':ObjectId(req.roadmap_id),'user_id':user['id']})
    except Exception:r=None
    if not r:raise HTTPException(404,'Roadmap not found')
    await mongo.assessments().insert_one({'user_id':user['id'],'roadmap_id':req.roadmap_id,'answers':req.answers,'created_at':datetime.now(timezone.utc)});return {'message':'Assessment saved'}
@app.post('/api/roadmap/regenerate')
async def regenerate(req:RegenerateRequest,user=Depends(current_user)):
    try:r=await mongo.roadmaps().find_one({'_id':ObjectId(req.roadmap_id),'user_id':user['id']})
    except Exception:r=None
    if not r:raise HTTPException(404,'Roadmap not found')
    scores=await get_scores(user['id']);target={'company':r.get('company',''),'role':r.get('role',''),'location':r.get('location',''),'stipend_or_ctc':r.get('stipend_or_ctc',''),'jd_text':r.get('jd_text',''),'assessment_answers':r.get('assessment_answers',[])};data=await generate_roadmap(target,scores,req.preferences,profile_context=await profile_context(user['id']),known_topics=await known_topics(user['id']));version=int(r.get('version',1))+1;new=dict(r);new.pop('_id',None);new.update({'version':version,'parent_roadmap_id':req.roadmap_id,'preferences':req.preferences,'analysis':data,'created_at':datetime.now(timezone.utc)});rid=await mongo.roadmaps().insert_one(new);return {'roadmap_id':str(rid.inserted_id),'version':version,**data}
@app.get('/api/roadmaps')
async def roadmaps(user=Depends(current_user)):
    out=[]
    async for r in mongo.roadmaps().find({'user_id':user['id']}).sort('created_at',-1):out.append(clean(r))
    return out
@app.delete('/api/roadmaps/{roadmap_id}')
async def delete_roadmap(roadmap_id:str,user=Depends(current_user)):
    try:oid=ObjectId(roadmap_id)
    except Exception:raise HTTPException(404,'Roadmap not found')
    result=await mongo.roadmaps().delete_one({'_id':oid,'user_id':user['id']})
    if not result.deleted_count:raise HTTPException(404,'Roadmap not found')
    return {'message':'Roadmap deleted','roadmap_id':roadmap_id}
@app.get('/api/roadmaps/{roadmap_id}')
async def roadmap(roadmap_id:str,user=Depends(current_user)):
    try:r=await mongo.roadmaps().find_one({'_id':ObjectId(roadmap_id),'user_id':user['id']})
    except Exception:r=None
    if not r:raise HTTPException(404,'Roadmap not found')
    return clean(r)
