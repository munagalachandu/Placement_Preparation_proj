from app.services.llm import llm

async def make_roadmap(company, role, gaps, preferences, retrieved=None):
    difficulty=preferences.get('difficulty','moderate'); hours=preferences.get('daily_hours',2); focus=preferences.get('focus','balanced'); retrieved=retrieved or []
    high=[g for g in gaps if g['priority'] in ('high','unknown','medium')][:10]
    fallback=[]
    for i,g in enumerate(high,1):
        skill=g['skill']
        fallback.append({
            'order':i,'skill':skill,'reason':f'{skill} has {g["priority"]} priority with {g["gap"]} points of estimated gap and {round(g["required_importance"]*100)}% JD importance.',
            'estimated_hours':max(3,round(4 + g['gap']*2)),
            'tasks':[
                f'Build a focused {skill} fundamentals checklist from the role requirements.',
                f'Complete 2–3 practical exercises that use {skill} in a realistic {role or "role"} scenario.',
                f'Create or extend one small implementation using {skill} and document the decisions.',
                f'Practice 3 interview questions covering the {skill} topics surfaced by the target role.'
            ],
            'details':{
                'outcome':f'Raise confidence in {skill} toward the selected target competency.',
                'practice':f'Use a small hands-on task rather than passive reading; keep the solution in a Git repository.',
                'interview_focus':f'Be able to explain trade-offs, debugging steps and practical use of {skill}.',
                'evidence_to_add':f'Add the completed implementation, test result or written explanation as new evidence.'
            }
        })
    context='\n'.join(x.get('text','')[:700] for x in retrieved[:8])
    prompt=f'''Create a detailed but practical placement preparation roadmap for {company} — {role}.
Preferences: {preferences}
Skill gaps: {gaps}
Retrieved company/interview/preparation context: {context}
Return ONLY JSON array of 5-10 objects with:
order, skill, reason, estimated_hours, tasks (4-6 concrete tasks), details {{outcome, practice, interview_focus, evidence_to_add}}, and resources (0-4 short resource descriptions).
Do not invent company-specific facts unless supported by the retrieved context. Make each task specific to the skill and role. Avoid generic repeated tasks.'''
    result=await llm.json(prompt,fallback)
    return result if isinstance(result,list) else fallback
