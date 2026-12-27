import re

from app.services.llm import llm
from app.services.skill_taxonomy import TAXONOMY, validate_requirements

# Keyword fallback uses the taxonomy itself, matched on word boundaries so
# e.g. Java is not detected inside JavaScript and SQL not inside MySQL.
def _pattern(names):
    alts = '|'.join(re.escape(n) for n in sorted(names, key=len, reverse=True))
    return re.compile(r'(?<![A-Za-z0-9+#-])(?:' + alts + r')(?![A-Za-z0-9+#-])', re.I)


_FALLBACK = [(name, _pattern([name] + TAXONOMY[name][1])) for name in TAXONOMY]


async def extract_requirements(jd_text, company, role):
    text = jd_text or ''
    # Importance from how the JD frames the skill: core requirement vs
    # 'good to have' / bonus, so assessment asks about core skills first.
    low = text.lower()
    def importance(pattern):
        for m in pattern.finditer(text):
            window = low[max(0, m.start() - 90):m.end() + 60]
            if any(k in window for k in ('deep expertise', 'expertise in', 'must have', 'required')):
                return 1.0
            if any(k in window for k in ('good to have', 'bonus', 'awareness of', 'familiarity')):
                return 0.4
        return 0.8
    fallback = [{'skill': name, 'category': TAXONOMY[name][0], 'importance': importance(pattern)}
                for name, pattern in _FALLBACK if pattern.search(text)]
    if not fallback:
        fallback = [{'skill': 'Python', 'category': 'language', 'importance': .8},
                    {'skill': 'Data Structures', 'category': 'core_cs', 'importance': .8}]
    prompt = f'''Extract only concrete technical skills from this job description: programming languages, frameworks/libraries, tools/platforms, databases, core computer science areas, and technical domains (e.g. Machine Learning, Computer Vision).
Do NOT return soft skills or vague process phrases (e.g. ownership, communication, teamwork, leadership, full life cycle development) - they cannot be evidenced and are not tracked.
Classify each skill into exactly one category: language, framework, tool_platform, database, core_cs, domain.
Normalize synonyms (e.g. JS -> JavaScript, Golang -> Go).
Return only JSON array [{{"skill":"Python","category":"language","importance":0.9}}]. Company={company}; Role={role}. JD:\n{text[:16000]}'''
    result = await llm.json(prompt, fallback, process='jd-skill-extraction')
    validated = validate_requirements(result if isinstance(result, list) else [])
    return validated or validate_requirements(fallback)
