# Architecture

The synopsis describes a persistent student competency profile, Knowledge Graph, RAG/company layer and agentic skill-gap analysis. The co-guide interaction additionally recommends multiple evidence sources, APIs where available, historical placement comparison, lightweight models for extraction and stronger models for reasoning.

## Runtime flow

1. User creates account.
2. User completes one-time base profile.
3. Academic data / resume / projects / coding profiles are ingested.
4. Evidence Extraction Agent converts each source into structured claims.
5. Evidence Validator assigns source, provenance, directness, recency and extraction confidence.
6. Knowledge Graph stores Student -> Skill -> Evidence relationships.
7. Dashboard renders the student's competency graph.
8. User creates a target:
   - company
   - role
   - JD
   - stipend/CTC if known
   - optional location/constraints
9. JD Agent extracts required skills and importance.
10. Company RAG retrieves company/JD/interview/PYQ evidence.
11. Historical Placement Agent retrieves relevant previously placed profiles.
12. Skill Matching Agent computes:
   - current competency
   - requirement importance
   - historical placement signal
   - evidence gaps
13. Dynamic Assessment Agent asks only unresolved/high-impact skills.
14. Roadmap Agent creates a prioritized plan.
15. User can modify skill ratings/topics.
16. Roadmap is regenerated and saved as a version.

## Why the graph and RAG are separate

Use Neo4j for:
- student
- skill
- course
- project
- evidence
- company
- role
- placement
- relationships

Use vector RAG for:
- JD text
- company pages
- interview experiences
- PYQs
- syllabus text
- preparation resources

Use SQL for:
- users
- saved roadmaps
- assessment answers
- ingestion jobs
- audit/version metadata

## Competency model

For skill s:

`evidence_score(s) = weighted_evidence / available_evidence`

Each evidence item contains:
- source_type
- source_id
- directness
- extraction_confidence
- recency
- corroboration
- optional verified flag

The final score is kept separate from historical placement probability.

### Source priors

Initial priors are configurable rather than claimed to be statistically learned:

- GitHub: 0.90
- LeetCode/coding platform: 0.90
- practical project: 0.85
- internship: 0.85
- certification: 0.65
- resume-only claim: 0.55
- academic evidence: 0.50
- self assessment: 0.35

These are **engineering priors**, not conclusions from the DSCE historical dataset. Change them after validation.

## Historical academic signal

The supplied dataset contains 136 students and placement relationships. The current analysis computes historical associations between placement outcome and academic aggregates such as mean SGPA, final/max CGPA and mean total marks.

The observed AUCs in the current supplied export are written to `backend/data/historical_weights.json` by the analysis script. This is an association measure, not proof of causality.

Academic weight should therefore be implemented as a configurable historical signal, not as a claim that academics alone cause placement.

## Critical anti-leakage rule

When evaluating a historical student, only use evidence that would have been available at the prediction cutoff. Do not train a model using post-placement information and then report it as a placement predictor.

## Future validation

Create a chronological evaluation:
- train/derive on earlier cohort
- validate on later cohort
- report AUC, precision@k, recall@k and calibration
- compare:
  1. JD-only
  2. JD + current profile
  3. JD + current profile + historical placement similarity

Do not train a large ML model until sample size is adequate.
