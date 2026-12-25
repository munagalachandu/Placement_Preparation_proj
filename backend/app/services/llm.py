import json,httpx
from app.config import settings
class LLMRouter:
    def __init__(self): self.providers=[x.strip().lower() for x in settings.llm_providers.split(',') if x.strip()]
    def config(self,p): return {'nvidia':(settings.nvidia_api_key,settings.nvidia_base_url,settings.nvidia_model),'groq':(settings.groq_api_key,settings.groq_base_url,settings.groq_model),'gemini':(settings.gemini_api_key,settings.gemini_base_url,settings.gemini_model)}.get(p,('','',''))
    def configured(self,p): return bool(self.config(p)[0])
    async def _call(self,p,prompt,system):
        key,base,model=self.config(p)
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as c:
            r=await c.post(base.rstrip('/')+'/chat/completions',headers={'Authorization':f'Bearer {key}','Content-Type':'application/json'},json={'model':model,'messages':[{'role':'system','content':system},{'role':'user','content':prompt}],'temperature':.2,'max_tokens':3500}); r.raise_for_status(); return r.json()['choices'][0]['message']['content']
    async def chat(self,prompt,system='You are a precise placement-preparation AI.'):
        for p in self.providers:
            if not self.configured(p):continue
            try:return await self._call(p,prompt,system)
            except Exception:continue
        return ''
    async def json(self,prompt,fallback):
        text=await self.chat(prompt,'Return valid JSON only. No markdown. No commentary.')
        if not text:return fallback
        text=text.strip().removeprefix('```json').removeprefix('```').removesuffix('```').strip()
        try:return json.loads(text)
        except Exception:return fallback
    def status(self):return {'order':self.providers,'configured':[p for p in self.providers if self.configured(p)],'fallback_enabled':len(self.providers)>1}
llm=LLMRouter()
