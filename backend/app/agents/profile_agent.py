from app.services.scoring import calculate_scores

def build_evidence_from_profile(profile):
    evidence=[]
    for skill in profile.get("skills",[]):
        evidence.append({"skill":skill,"source_type":"resume","source_id":"profile","description":"Declared profile skill","value":3,"verified":False})
    for p in profile.get("projects",[]):
        for skill in p.get("skills",[]):
            evidence.append({"skill":skill,"source_type":"project","source_id":p.get("name","project"),"description":p.get("description","")[:300],"value":4,"verified":False})
    for x in profile.get("internships",[]):
        for skill in x.get("skills",[]):
            evidence.append({"skill":skill,"source_type":"internship","source_id":x.get("company","internship"),"description":x.get("role",""),"value":4,"verified":True})
    return evidence

def score_profile(profile, extra_evidence):
    evidence=build_evidence_from_profile(profile)+extra_evidence
    return evidence, calculate_scores(evidence)
