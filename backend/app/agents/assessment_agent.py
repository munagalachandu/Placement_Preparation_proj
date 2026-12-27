import re

from app.services.llm import llm
from app.services.skill_taxonomy import TAXONOMY, canonical_skill


def _jd_context(skill, jd_text):
    """Pull the JD lines that mention this skill, plus the role's main work.

    Questions must be grounded in what this JD actually asks for, not in a
    generic template for the skill.
    """
    text = re.sub(r'\s+', ' ', jd_text or '')
    sentences = [s.strip(' ➢|\u200b') for s in re.split(r'➢|(?<=[.!?])\s+', text) if len(s.strip()) > 25]
    name, _ = canonical_skill(skill)
    aliases = [skill] + (TAXONOMY[name][1] if name in TAXONOMY else [])
    # Prefer the most technical mention (requirements/responsibilities),
    # not culture text that happens to contain the word (e.g. verb 'go').
    tech_words = ('expertise', 'experience', 'knowledge', 'understanding', 'develop',
                  'build', 'design', 'programming', 'language', 'stack', 'platform',
                  'database', 'cloud', 'deploy', 'code', 'awareness', 'familiarity')
    scored = []
    for sentence in sentences:
        if any(re.search(r'(?<![A-Za-z0-9+#-])' + re.escape(a) + r'(?![A-Za-z0-9+#-])', sentence, re.I)
               for a in aliases):
            low = sentence.lower()
            score = sum(2 for w in tech_words if w in low)
            score += 3 if '/' in sentence else 0
            score -= 5 if any(w in low for w in ('culture', 'colleagues', 'join us', 'attitude')) else 0
            scored.append((score, sentence))
    mention = max(scored)[1] if scored and max(scored)[0] > 0 else ''
    work = ''
    for sentence in sentences:
        low = sentence.lower()
        if any(k in low for k in ('develop and maintain', 'develop', 'responsible for',
                                  'own the', 'work on', 'developing')) and len(sentence) < 220:
            work = sentence
            break
    return mention[:220], work[:220]


# Concrete proficiency levels per skill category. The scenario in the prompt
# comes from the JD; these describe what the student can do in it.
_LEVELS = {
    'language': [
        'I would need step-by-step guidance to write or debug {s} code.',
        'I can write basic {s} programs/scripts using documentation.',
        'I can build and debug a practical {s} service or automation tool independently, with unit tests.',
        'I can design maintainable, scalable {s} code, optimise it and explain design trade-offs.',
    ],
    'framework': [
        'I would need a walkthrough to set up and use {s}.',
        'I can build basic features with {s} by following examples/documentation.',
        'I can build, test and debug a complete feature with {s} independently.',
        'I can design the architecture around {s}, handle performance/scaling and justify the choices.',
    ],
    'tool_platform': [
        'I have little practical experience with {s} and would need guidance.',
        'I can use {s} for basic tasks by following documentation.',
        'I can set up, operate and troubleshoot {s} independently in a real project.',
        'I can design how {s} is used across a system, including reliability, monitoring and cost.',
    ],
    'database': [
        'I would need step-by-step guidance to query or debug {s}.',
        'I can write basic queries and simple schema changes in {s}.',
        'I can design schemas/indexes, write complex queries and debug performance issues in {s}.',
        'I can tune {s} at scale, reason about execution plans, replication and data modelling trade-offs.',
    ],
    'core_cs': [
        'I know the basic terms of {s} but would need guidance to apply them.',
        'I understand the main concepts of {s} and can apply them in simple cases.',
        'I can apply {s} independently to real design/coding problems and explain my reasoning.',
        'I can evaluate alternatives in {s}, handle edge cases at scale and justify the final design.',
    ],
    'domain': [
        'I would need detailed guidance to do practical work in {s}.',
        'I understand the main concepts of {s} and can follow a guided implementation.',
        'I can build and evaluate a practical {s} solution independently.',
        'I can design the full {s} approach, compare alternatives and justify metrics and trade-offs.',
    ],
}


def _fallback_question(skill, company, role, jd_text):
    mention, work = _jd_context(skill, jd_text)
    where = f'the {role} role at {company}' if role and company else 'this role'
    if mention:
        prompt = (f'This JD says: "{mention}" '
                  f'For {where}, which best describes what you can do with {skill} today?')
    elif work:
        prompt = (f'In {where}, the work includes: "{work}" '
                  f'Which best describes what you can do with {skill} in that work today?')
    else:
        prompt = f'For {where}, which best describes what you can do with {skill} today?'
    _, category = canonical_skill(skill)
    levels = _LEVELS.get(category or 'domain', _LEVELS['domain'])
    return prompt, [level.format(s=skill) for level in levels]


async def make_questions(gaps, company='', role='', jd_text=''):
    candidates = [g for g in gaps if g.get('unknown') or (g.get('confidence', 0) < .55 and g.get('gap', 0) >= 1.25)]
    candidates = candidates[:8]
    if not candidates:
        return []

    prompt = f'''Create one self-assessment question for each skill below. This measures the student's current proficiency; it is NOT a knowledge test.
Each question must be grounded in this JD: build the scenario from the JD's actual responsibilities and how the skill is used there (quote or paraphrase the relevant JD work), not a generic template. The topic must name that JD context (e.g. 'Go for cloud infrastructure tooling'), never '<skill> practical application'. Options must describe concrete abilities in that scenario. The questions must be different from one another.
Options must be exactly 4 proficiency levels in increasing order, written in first person and specific to the skill:
level 1: basic awareness, needs step-by-step guidance;
level 2: can do basic tasks with documentation/help;
level 3: can do practical tasks independently;
level 4: can design, debug, optimise and explain trade-offs.
Never write quiz-style options where one answer is correct and the others are wrong. A student who does not know the topic must still be able to answer honestly.
Return ONLY JSON: [{{"skill":"...","topic":"...","importance":0.9,"prompt":"...","options":["...","...","...","..."]}}].
Company: {company}
Role: {role}
JD: {jd_text[:12000]}
Skills needing assessment: {candidates}'''
    fallback = []
    for g in candidates:
        prompt_text, options = _fallback_question(g['skill'], company, role, jd_text)
        mention,_work=_jd_context(g['skill'],jd_text)
        fallback.append({'skill':g['skill'],'topic':(mention[:80] if mention else f"{g['skill']} in this role"),'importance':g.get('required_importance',1),'prompt':prompt_text,'options':options})
    result = await llm.json(prompt, fallback)
    if not isinstance(result, list):
        return fallback
    # Keep only safe, usable question objects and fall back per skill if needed.
    by_skill = {x['skill'].lower(): x for x in fallback}
    candidate_skills = {g['skill'].lower() for g in candidates}
    out=[]
    for item in result:
        if not isinstance(item, dict) or not item.get('skill') or not item.get('prompt') or not isinstance(item.get('options'), list) or len(item['options']) != 4:
            continue
        if str(item['skill']).lower() not in candidate_skills:
            continue
        item['options'] = [str(x) for x in item['options']]
        out.append(item)
    existing = {x['skill'].lower() for x in out}
    for f in fallback:
        if f['skill'].lower() not in existing:
            out.append(f)
    return out[:8]
