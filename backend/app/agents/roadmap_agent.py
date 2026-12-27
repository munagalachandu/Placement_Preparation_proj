from datetime import date, datetime

from app.services.llm import llm

_DIFFICULTY_SCALE = {'beginner': 0.7, 'moderate': 1.0, 'challenging': 1.3, 'intensive': 1.6}
_PRIORITY_RANK = {'high': 0, 'unknown': 1, 'medium': 2, 'low': 3}


def _days_available(preferences):
    deadline = preferences.get('deadline') or ''
    if not deadline:
        return None
    try:
        target = datetime.strptime(str(deadline)[:10], '%Y-%m-%d').date()
    except ValueError:
        return None
    return max(0, (target - date.today()).days)


def _apply_preferences(gaps, preferences):
    """Deterministically apply user adjustments to the gap list.

    Returns (selected gaps in plan order, schedule summary). Preferences are
    enforced in code, not left to the LLM prompt, so they work identically
    with or without an LLM provider.
    """
    priorities = preferences.get('skill_priorities') or {}
    targets = preferences.get('target_competency') or {}
    skip_known = preferences.get('skip_known', True)
    scale = _DIFFICULTY_SCALE.get(preferences.get('difficulty', 'moderate'), 1.0)
    daily_hours = float(preferences.get('daily_hours', 2) or 2)

    adjusted = []
    for g in gaps:
        item = dict(g)
        if item['skill'] in priorities:
            item['priority'] = priorities[item['skill']]
        if item['skill'] in targets:
            # User-chosen target level replaces JD-importance target.
            item['gap'] = round(max(0.0, float(targets[item['skill']]) - item.get('current_rating', 0)), 2)
        if skip_known and item.get('gap', 0) < 1.25 and not item.get('unknown'):
            continue
        if item['priority'] == 'low' and item.get('gap', 0) < 1.25:
            continue
        item['estimated_hours'] = max(2, round((4 + item['gap'] * 2) * scale))
        adjusted.append(item)

    optimization = preferences.get('optimization', 'interview_readiness')
    if optimization == 'jd_coverage':
        adjusted.sort(key=lambda g: -g.get('required_importance', 0))
    elif optimization == 'close_gaps':
        adjusted.sort(key=lambda g: -g.get('gap', 0))
    else:  # interview_readiness / balanced: user priority first, then gap
        adjusted.sort(key=lambda g: (_PRIORITY_RANK.get(g['priority'], 2), -g.get('gap', 0)))
    adjusted = adjusted[:10]

    # Fit the plan into the time actually available.
    days = _days_available(preferences)
    budget = round(days * daily_hours) if days is not None else None
    trimmed = []
    if budget is not None and adjusted:
        total = sum(g['estimated_hours'] for g in adjusted)
        if total > budget:
            # Keep every selected skill; compress hours proportionally to
            # fit the available time instead of dropping skills. Higher
            # priority/gap skills keep proportionally more hours.
            for item in adjusted:
                item['estimated_hours'] = max(1, round(item['estimated_hours'] * budget / total))
            # Fix rounding drift against the budget, adjusting the
            # lowest-priority skills first.
            while sum(g['estimated_hours'] for g in adjusted) > budget:
                for item in reversed(adjusted):
                    if item['estimated_hours'] > 1:
                        item['estimated_hours'] -= 1
                        break
                else:
                    break
    total_hours = sum(g['estimated_hours'] for g in adjusted)
    schedule = {
        'total_hours': total_hours,
        'daily_hours': daily_hours,
        'estimated_days': round(total_hours / daily_hours, 1) if daily_hours else None,
        'deadline': preferences.get('deadline') or None,
        'days_available': days,
        'budget_hours': budget,
        'fits_deadline': (budget is None or total_hours <= budget),
        'trimmed_skills': trimmed,
    }
    return adjusted, schedule


def _tasks(skill, role, preferences):
    focus = preferences.get('focus', 'balanced')
    learning = preferences.get('learning_preferences') or []
    tasks = [f'Build a focused {skill} fundamentals checklist from the role requirements.']
    if focus in ('coding', 'balanced') or 'coding' in learning:
        tasks.append(f'Complete 2-3 practical exercises that use {skill} in a realistic {role or "role"} scenario.')
    if focus in ('concepts', 'balanced'):
        tasks.append(f'Study the core {skill} concepts and write short notes explaining them in your own words.')
    if 'projects' in learning or focus == 'balanced':
        tasks.append(f'Create or extend one small implementation using {skill} and document the decisions.')
    if focus in ('interview', 'balanced'):
        tasks.append(f'Practice 3 interview questions covering the {skill} topics surfaced by the target role.')
    if 'videos' in learning:
        tasks.append(f'Watch a focused {skill} tutorial series and note the key points.')
    if 'reading' in learning or 'documentation' in learning:
        tasks.append(f'Read the official {skill} documentation sections relevant to this role.')
    return tasks[:6]


async def make_roadmap(company, role, gaps, preferences, retrieved=None):
    preferences = preferences or {}
    selected, schedule = _apply_preferences(gaps, preferences)
    fallback = []
    for i, g in enumerate(selected, 1):
        skill = g['skill']
        fallback.append({
            'order': i, 'skill': skill,
            'reason': f'{skill} has {g["priority"]} priority with {g["gap"]} points of estimated gap and {round(g["required_importance"] * 100)}% JD importance.',
            'estimated_hours': g['estimated_hours'],
            'tasks': _tasks(skill, role, preferences),
            'details': {
                'outcome': f'Raise confidence in {skill} toward the selected target competency.',
                'practice': 'Use a small hands-on task rather than passive reading; keep the solution in a Git repository.',
                'interview_focus': f'Be able to explain trade-offs, debugging steps and practical use of {skill}.',
                'evidence_to_add': 'Add the completed implementation, test result or written explanation as new evidence.',
            },
        })
    context = '\n'.join(x.get('text', '')[:700] for x in (retrieved or [])[:8])
    # The LLM may only rewrite task wording within the deterministic plan:
    # same skills, same order, same hours. Anything else is rejected.
    prompt = f'''Rewrite the tasks in this placement preparation plan for {company} — {role} to be specific to each skill and role.
Keep exactly the same skills, order and estimated_hours. Do not add or remove skills.
Preferences: {preferences}
Plan: {fallback}
Retrieved company/interview context: {context}
Return ONLY the JSON array with order, skill, reason, estimated_hours, tasks (4-6 concrete tasks), details {{outcome, practice, interview_focus, evidence_to_add}}, resources (0-4).
Do not invent company-specific facts unless supported by the retrieved context.'''
    result = await llm.json(prompt, fallback)
    plan = fallback
    if isinstance(result, list) and len(result) == len(fallback):
        if all(isinstance(r, dict) and r.get('skill') == f['skill'] for r, f in zip(result, fallback)):
            plan = []
            for r, f in zip(result, fallback):
                merged = {**f, **r, 'order': f['order'], 'skill': f['skill'],
                          'estimated_hours': f['estimated_hours']}
                plan.append(merged)
    return {'plan': plan, 'schedule': schedule}
