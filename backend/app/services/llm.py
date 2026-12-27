import json, logging, httpx
from app.config import settings

logger = logging.getLogger('placement.llm')
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(name)s: %(message)s', datefmt='%H:%M:%S'))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


def _extract_json(text):
    """Parse JSON from an LLM response, tolerating fences and prose around it."""
    cleaned = text.strip().removeprefix('```json').removeprefix('```').removesuffix('```').strip()
    try:
        return json.loads(cleaned)
    except Exception:
        pass
    # Find the outermost [...] or {...} span and try that.
    for opener, closer in (('[', ']'), ('{', '}')):
        start, end = cleaned.find(opener), cleaned.rfind(closer)
        if start != -1 and end > start:
            try:
                return json.loads(cleaned[start:end + 1])
            except Exception:
                continue
    return None


class LLMRouter:
    def __init__(self):
        self.providers = [x.strip().lower() for x in settings.llm_providers.split(',') if x.strip()]
        configured = [p for p in self.providers if self.configured(p)]
        if configured:
            logger.info('LLM providers configured: %s (try order: %s)', ', '.join(configured), ' -> '.join(self.providers))
        else:
            logger.warning('No LLM provider configured (no API key in backend/.env). '
                           'Every process will use its deterministic/template fallback.')

    def config(self, p):
        return {'nvidia': (settings.nvidia_api_key, settings.nvidia_base_url, settings.nvidia_model),
                'groq': (settings.groq_api_key, settings.groq_base_url, settings.groq_model),
                'gemini': (settings.gemini_api_key, settings.gemini_base_url, settings.gemini_model)}.get(p, ('', '', ''))

    def configured(self, p):
        return bool(self.config(p)[0])

    async def _call(self, p, prompt, system):
        key, base, model = self.config(p)
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as c:
            r = await c.post(base.rstrip('/') + '/chat/completions',
                             headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                             json={'model': model,
                                   'messages': [{'role': 'system', 'content': system},
                                                {'role': 'user', 'content': prompt}],
                                   'temperature': .2, 'max_tokens': 8000})
            r.raise_for_status()
            return r.json()['choices'][0]['message']['content']

    async def chat(self, prompt, system='You are a precise placement-preparation AI.', process='llm'):
        configured = [p for p in self.providers if self.configured(p)]
        if not configured:
            logger.info('[%s] No LLM configured -> using fallback', process)
            return ''
        for p in self.providers:
            if not self.configured(p):
                logger.info('[%s] Provider %s has no API key, skipping', process, p)
                continue
            try:
                logger.info('[%s] Calling LLM provider %s (model %s)...', process, p, self.config(p)[2])
                text = await self._call(p, prompt, system)
                if not (text or '').strip():
                    logger.warning('[%s] LLM provider %s returned empty content '
                                   '(reasoning models can do this when max_tokens is consumed by reasoning), trying next provider', process, p)
                    continue
                logger.info('[%s] LLM provider %s responded (%d chars)', process, p, len(text))
                return text
            except Exception as exc:
                logger.warning('[%s] LLM provider %s failed (%s), trying next provider', process, p, exc)
                continue
        logger.warning('[%s] All LLM providers failed -> using fallback', process)
        return ''

    async def json(self, prompt, fallback, process='llm'):
        text = await self.chat(prompt, 'Return valid JSON only. No markdown. No commentary.', process=process)
        if not text:
            logger.info('[%s] Result source: FALLBACK (template/deterministic)', process)
            return fallback
        parsed = _extract_json(text)
        if parsed is not None:
            logger.info('[%s] Result source: LLM (valid JSON)', process)
            return parsed
        logger.warning('[%s] LLM returned invalid JSON -> using fallback. Result source: FALLBACK. '
                       'Response started with: %r', process, text.strip()[:200])
        return fallback

    def status(self):
        return {'order': self.providers,
                'configured': [p for p in self.providers if self.configured(p)],
                'fallback_enabled': len(self.providers) > 1}


llm = LLMRouter()
