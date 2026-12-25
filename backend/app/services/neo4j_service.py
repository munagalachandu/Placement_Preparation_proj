from neo4j import GraphDatabase
from app.config import settings

class Neo4jService:
    def __init__(self):
        try:self.driver=GraphDatabase.driver(settings.neo4j_uri,auth=(settings.neo4j_user,settings.neo4j_password))
        except Exception:self.driver=None
    def student_graph(self,student_id):
        if not self.driver:return {'nodes':[],'edges':[]}
        q='''MATCH (s:Student {usn:$usn})-[r]-(n) RETURN type(r) rel, labels(n)[0] label, coalesce(n.name,n.title,n.usn,n.id,'') name LIMIT 200'''
        try:
            with self.driver.session() as ses:
                rows=list(ses.run(q,usn=student_id)); nodes={'student':{'id':'student','label':'Student','name':student_id}}; edges=[]
                for i,row in enumerate(rows):
                    nid=f'n{i}'; nodes[nid]={'id':nid,'label':row['label'],'name':row['name']}; edges.append({'source':'student','target':nid,'label':row['rel']})
                return {'nodes':list(nodes.values()),'edges':edges}
        except Exception:return {'nodes':[],'edges':[]}
    def reasoning(self,student_id,skill):
        if not self.driver:return {'paths':[],'signals':[]}
        q='''MATCH p=(s:Student {usn:$usn})-[*1..4]-(x) WHERE toLower(coalesce(x.name,x.title,x.skill,x.description,'')) CONTAINS toLower($skill) RETURN [n IN nodes(p)|{label:labels(n)[0],name:coalesce(n.name,n.title,n.skill,n.usn,n.id,'')}] path LIMIT 25'''
        try:
            with self.driver.session() as ses:return {'paths':[r['path'] for r in ses.run(q,usn=student_id,skill=skill)]}
        except Exception:return {'paths':[]}
    def close(self):
        if self.driver:self.driver.close()
neo4j=Neo4jService()
