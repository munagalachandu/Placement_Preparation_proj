from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    app_env:str='development';mongodb_uri:str='mongodb://localhost:27017';mongodb_db:str='placement_ai';jwt_secret:str='change-me';jwt_expire_minutes:int=1440
    neo4j_uri:str='bolt://localhost:7687';neo4j_user:str='neo4j';neo4j_password:str='password';llm_providers:str='nvidia,groq,gemini';llm_timeout_seconds:int=90
    nvidia_api_key:str='';nvidia_base_url:str='https://integrate.api.nvidia.com/v1';nvidia_model:str='meta/llama-3.1-8b-instruct'
    groq_api_key:str='';groq_base_url:str='https://api.groq.com/openai/v1';groq_model:str='openai/gpt-oss-20b'
    gemini_api_key:str='';gemini_base_url:str='https://generativelanguage.googleapis.com/v1beta/openai';gemini_model:str='gemini-3.8-flash'
    github_token:str='';rag_dir:str='rag_corpus';upload_dir:str='uploads';max_upload_mb:int=10;cors_origins:str='http://localhost:5173'
    model_config=SettingsConfigDict(env_file='.env',extra='ignore')
settings=Settings()
