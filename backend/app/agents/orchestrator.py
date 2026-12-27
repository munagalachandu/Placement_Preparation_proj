from app.agents.jd_agent import extract_requirements
from app.agents.assessment_agent import make_questions
from app.agents.roadmap_agent import make_roadmap
from app.agents.historical_agent import historical_company_signal
from app.services.scoring import gap_list
from app.services.rag import rag

async def analyze_target(target,scores):
    required=await extract_requirements(target.get('jd_text',''),target.get('company',''),target.get('role',''))
    gaps=gap_list(scores,required)
    questions=await make_questions(gaps, target.get('company',''), target.get('role',''), target.get('jd_text',''))
    query=f"{target.get('company','')} {target.get('role','')} interview experience PYQ skills"
    retrieved=rag.search(query,k=10)
    return {
        'requirements':required,
        'gaps':gaps,
        'assessment_questions':questions,
        'historical':historical_company_signal(target.get('company','')),
        'retrieved_context':retrieved
    }

async def generate_roadmap(target,scores,preferences,profile_context=None,known_topics=None):
    adjusted=dict(scores)
    for a in target.get('assessment_answers',[]):
        s=a.get('skill');r=a.get('rating')
        if s and r is not None:
            cur=adjusted.get(s,{'rating':0,'confidence':0})
            adjusted[s]={
                **cur,
                'rating':max(float(cur.get('rating',0)),float(r)),
                'confidence':max(float(cur.get('confidence',0)),.65)
            }
    analysis=await analyze_target(target,adjusted)
    roadmap=await make_roadmap(
        target.get('company',''),target.get('role',''),analysis['gaps'],
        preferences,analysis.get('retrieved_context'),
        profile_context=profile_context,jd_text=target.get('jd_text',''),known_topics=known_topics
    )
    analysis['plan']=roadmap['plan']
    analysis['schedule']=roadmap['schedule']
    analysis['preferences']=preferences
    return analysis
