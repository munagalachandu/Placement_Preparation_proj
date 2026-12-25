from pathlib import Path
import csv
DATA=Path(__file__).resolve().parents[1]/'data'
def historical_company_signal(company):
 p=DATA/'rels_PLACED_AT.csv';count=0
 if p.exists():
  try:
   with p.open(encoding='utf-8-sig') as f:
    for row in csv.DictReader(f):
     if company.lower() in ' '.join(row.values()).lower():count+=1
  except Exception:pass
 return {'company':company,'students':count,'note':'Historical placement signal only; not a placement guarantee.'}
