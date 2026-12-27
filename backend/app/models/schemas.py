from pydantic import BaseModel,Field
from typing import Optional,List,Dict,Any

class RegisterRequest(BaseModel):
    name:str=Field(min_length=2)
    email:str
    password:str=Field(min_length=6)

class LoginRequest(BaseModel):
    email:str
    password:str

class ProfileRequest(BaseModel):
    name:str=''
    phone:str=''
    college:str='Dayananda Sagar College of Engineering'
    degree:str='BE'
    branch:str='Artificial Intelligence & Machine Learning'
    graduation_year:int=2027
    cgpa:Optional[float]=None
    summary:str=''
    skills:List[str]=Field(default_factory=list)
    excluded_skills:List[str]=Field(default_factory=list)
    known_topics:Dict[str,List[str]]=Field(default_factory=dict)
    projects:List[Dict[str,Any]]=Field(default_factory=list)
    internships:List[Dict[str,Any]]=Field(default_factory=list)
    certifications:List[Dict[str,Any]]=Field(default_factory=list)
    achievements:List[Dict[str,Any]]=Field(default_factory=list)
    github:str=''
    leetcode:str=''
    codechef:str=''

class EvidenceRequest(BaseModel):
    skill:str
    source_type:str
    source_id:str=''
    description:str=''
    value:Optional[float]=None
    verified:bool=False

class TargetRequest(BaseModel):
    company:str=''
    role:str=''
    location:str=''
    stipend_or_ctc:str=''
    jd_text:str=''
    jd_filename:str=''
    company_urls:List[str]=Field(default_factory=list)
    interview_urls:List[str]=Field(default_factory=list)
    preferences:Dict[str,Any]=Field(default_factory=lambda:{
        'difficulty':'moderate','daily_hours':2,'focus':'balanced',
        'deadline':'','optimization':'interview_readiness',
        'skill_priorities':{},'target_competency':{},
        'skip_known':True,'learning_preferences':['coding','projects','documentation']
    })
    assessment_answers:List[Dict[str,Any]]=Field(default_factory=list)

class AssessmentSubmit(BaseModel):
    roadmap_id:str
    answers:List[Dict[str,Any]]

class RegenerateRequest(BaseModel):
    roadmap_id:str
    preferences:Dict[str,Any]=Field(default_factory=dict)

class URLCollectRequest(BaseModel):
    urls:List[str]
    company:str=''
    role:str=''
    source_type:str='company_web'

class RAGSearchRequest(BaseModel):
    query:str
    k:int=8
    source_type:Optional[str]=None
