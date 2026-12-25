from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ASCENDING,DESCENDING
from app.config import settings
class MongoService:
    def __init__(self):self.client=AsyncIOMotorClient(settings.mongodb_uri,serverSelectionTimeoutMS=5000);self.db=self.client[settings.mongodb_db]
    async def ping(self):await self.client.admin.command('ping');return True
    async def initialize(self):
        await self.client.admin.command('ping'); existing=await self.db.list_collection_names()
        for n in ['users','student_profiles','evidence','companies','job_descriptions','assessments','roadmaps','documents','integrations','rag_documents']:
            if n not in existing:await self.db.create_collection(n)
        await self.users().create_index('email',unique=True);await self.profiles().create_index('user_id',unique=True);await self.evidence().create_index([('user_id',ASCENDING),('skill',ASCENDING)]);await self.roadmaps().create_index([('user_id',ASCENDING),('created_at',DESCENDING)]);await self.documents().create_index([('user_id',ASCENDING),('sha256',ASCENDING)]);await self.rag_documents().create_index([('user_id',ASCENDING),('source_type',ASCENDING)])
    async def close(self):self.client.close()
    def users(self):return self.db.users
    def profiles(self):return self.db.student_profiles
    def evidence(self):return self.db.evidence
    def companies(self):return self.db.companies
    def jds(self):return self.db.job_descriptions
    def assessments(self):return self.db.assessments
    def roadmaps(self):return self.db.roadmaps
    def documents(self):return self.db.documents
    def integrations(self):return self.db.integrations
    def rag_documents(self):return self.db.rag_documents
mongo=MongoService()
