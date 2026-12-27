from app.services.llm import llm


def _fallback_question(skill, company, role, jd_text):
    s = skill.lower()
    if any(k in s for k in ('sql', 'mysql', 'postgres', 'database')):
        prompt = f'For the {role or "target"} role at {company or "this company"}, you are given a production dataset with duplicate records and slow queries. What would you be most comfortable doing?'
        options = [
            'I would need step-by-step guidance to write or debug the query.',
            'I can write basic SELECT, filtering and simple joins.',
            'I can design joins, aggregations, indexes and debug common query issues.',
            'I can optimize complex queries, reason about execution plans and choose schema/index strategies.',
        ]
    elif any(k in s for k in ('machine learning', 'deep learning', 'nlp', 'pytorch', 'tensorflow')):
        prompt = f'For the {role or "target"} role at {company or "this company"}, a model performs well on training data but poorly in validation. How independently could you diagnose and improve it?'
        options = [
            'I can identify the problem only with detailed guidance.',
            'I understand common causes such as overfitting and data leakage.',
            'I can run experiments, select metrics and apply suitable fixes independently.',
            'I can design the diagnosis, compare alternatives, debug the pipeline and justify the final approach.',
        ]
    elif any(k in s for k in ('aws', 'azure', 'gcp', 'cloud')):
        prompt = f'For the {role or "target"} role at {company or "this company"}, you need to deploy a small service in the cloud. Which level best describes what you can do today?'
        options = [
            'I have little practical cloud experience and would need a walkthrough.',
            'I can use basic cloud services by following documentation.',
            'I can deploy a service, configure access and troubleshoot common issues independently.',
            'I can design a secure, observable deployment and reason about networking, IAM, scaling and cost.',
        ]
    elif any(k in s for k in ('testing', 'pytest', 'selenium', 'playwright')):
        prompt = f'For the {role or "target"} role at {company or "this company"}, a feature must be released without breaking existing behavior. How would you approach testing it?'
        options = [
            'I would mainly rely on manual checks or need a test plan from someone else.',
            'I can write basic unit tests for individual functions.',
            'I can design unit and integration tests and investigate failures independently.',
            'I can build a layered test strategy, automate critical paths, diagnose flaky tests and use coverage intelligently.',
        ]
    elif any(k in s for k in ('git', 'github', 'version control')):
        prompt = f'In a team working on the {role or "target"} role, a feature branch conflicts with recent changes on main. How comfortable are you resolving the situation?'
        options = [
            'I would need someone to guide me through the conflict.',
            'I can commit, pull and resolve simple conflicts with guidance.',
            'I can independently use branches, rebase/merge and resolve normal conflicts.',
            'I can choose a safe branching strategy, recover from mistakes and explain the trade-offs of merge vs rebase.',
        ]
    elif any(k in s for k in ('rest', 'api', 'fastapi', 'node.js', 'express')):
        prompt = f'For the {role or "target"} role at {company or "this company"}, you need to expose a service through an API. How independently can you design and implement it?'
        options = [
            'I would need an existing example and guidance for most of the implementation.',
            'I can create simple endpoints and handle basic request/response data.',
            'I can design CRUD endpoints, validation, authentication and tests independently.',
            'I can design versioned APIs, error contracts, security, observability, performance and testing strategy.',
        ]
    else:
        prompt = f'For the {role or "target"} role at {company or "this company"}, describe how you would use {skill} to solve a realistic task from the job description.'
        options = [
            f'I have not used {skill} in a practical setting yet.',
            f'I understand the main concepts of {skill} but need guidance to apply them.',
            f'I can implement a practical {skill} task independently using documentation when needed.',
            f'I can design, debug, optimize and explain a {skill}-based solution in a real project.',
        ]
    return prompt, options


async def make_questions(gaps, company='', role='', jd_text=''):
    candidates = [g for g in gaps if g.get('unknown') or (g.get('confidence', 0) < .55 and g.get('gap', 0) >= 1.25)]
    candidates = candidates[:8]
    if not candidates:
        return []

    prompt = f'''Create one self-assessment question for each skill below. This measures the student's current proficiency; it is NOT a knowledge test.
Each question asks what the student can do today with that skill, in the company/role/JD context. The questions must be different from one another.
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
        fallback.append({'skill':g['skill'],'topic':f"{g['skill']} practical application",'importance':g.get('required_importance',1),'prompt':prompt_text,'options':options})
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
