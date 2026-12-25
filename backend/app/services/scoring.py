SOURCE_WEIGHT={'github':.90,'leetcode':.90,'codechef':.85,'project':.85,'internship':.85,'certification':.65,'course':.55,'academic':.50,'resume':.55,'achievement':.70,'publication':.70,'self_assessment':.35,'assessment':.50,'rag':.45}

ALIASES={
    'nodejs':'Node.js','node js':'Node.js','node':'Node.js',
    'js':'JavaScript','javascript':'JavaScript','typescript':'TypeScript',
    'github':'GitHub','leetcode':'LeetCode','power bi':'Power BI','powerbi':'Power BI',
    'rest api':'REST APIs','rest apis':'REST APIs','c++':'C++','c plus plus':'C++',
    'mysql':'MySQL','sql':'SQL','python':'Python','machine learning':'Machine Learning',
}

def canonical_skill(value):
    raw=' '.join(str(value or '').strip().split())
    return ALIASES.get(raw.lower(), raw)

def calculate_scores(evidence, excluded=None):
    excluded={canonical_skill(x).lower() for x in (excluded or [])}
    grouped={}
    for e in evidence:
        skill=canonical_skill(e.get('skill',''))
        if not skill or skill.lower() in excluded:continue
        value=max(0,min(5,float(e.get('value',3) if e.get('value') is not None else 3))); weight=SOURCE_WEIGHT.get(str(e.get('source_type','resume')).lower(),.5)
        if e.get('verified'):weight=min(1,weight+.1)
        grouped.setdefault(skill,[]).append((value,weight,e))
    out={}
    for skill,vals in grouped.items():
        tw=sum(x[1] for x in vals) or 1; rating=sum(x[0]*x[1] for x in vals)/tw; confidence=min(1,(sum(x[1] for x in vals)/len(vals))*(1-.5**len(vals)))
        out[skill]={'rating':round(rating,2),'confidence':round(confidence,2),'proof_count':len(vals),'sources':sorted(set(str(x[2].get('source_type','')).lower() for x in vals))}
    return out

def gap_list(scores,required):
    gaps=[]
    for r in required:
        skill=canonical_skill(r.get('skill','')); current=scores.get(skill,{}).get('rating'); conf=scores.get(skill,{}).get('confidence',0); unknown=current is None or conf<.35; current=0 if current is None else current; importance=float(r.get('importance',1)); gap=max(0,importance*5-current)
        priority='unknown' if unknown else ('high' if gap>=2.5 else 'medium' if gap>=1.25 else 'low')
        gaps.append({'skill':skill,'current_rating':round(current,2),'confidence':conf,'required_importance':importance,'gap':round(gap,2),'priority':priority,'unknown':unknown})
    return sorted(gaps,key=lambda x:(x['priority']=='high',x['priority']=='unknown',x['gap']),reverse=True)
