from pathlib import Path
import json
import pandas as pd
from sklearn.metrics import roc_auc_score

BASE = Path(__file__).resolve().parents[1]
students = pd.read_csv(BASE / "backend/data/nodes_Student.csv")
sem = pd.read_csv(BASE / "backend/data/rels_HAS_SEMESTER_RESULT.csv")
placed = pd.read_csv(BASE / "backend/data/rels_PLACED_AT.csv")

students["placed"] = students["id"].isin(placed["start"]).astype(int)
for c in ["sgpa", "cgpa", "total_marks"]:
    sem[c] = pd.to_numeric(sem[c], errors="coerce")

agg = sem.groupby("start").agg(
    mean_sgpa=("sgpa", "mean"),
    final_cgpa=("cgpa", "max"),
    mean_total_marks=("total_marks", "mean"),
    semester_count=("sgpa", "count"),
)

df = students.set_index("id").join(agg)

metrics = {}
for c in ["mean_sgpa", "final_cgpa", "mean_total_marks"]:
    x = df[[c, "placed"]].dropna()
    metrics[c] = {
        "auc": float(roc_auc_score(x["placed"], x[c])),
        "n": int(len(x)),
        "interpretation": "association with historical placement outcome; not causal"
    }

out = {
    "dataset_students": int(len(students)),
    "placed_students": int(students["placed"].sum()),
    "academic_signal": metrics,
    "method": "ROC-AUC of academic aggregate vs historical placement outcome",
    "warning": "Do not interpret AUC as a causal weight. Validate chronologically and account for sample size."
}

out_path = BASE / "backend/data/historical_weights.json"
out_path.write_text(json.dumps(out, indent=2))
print(json.dumps(out, indent=2))
