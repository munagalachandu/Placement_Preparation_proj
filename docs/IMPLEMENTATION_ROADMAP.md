# Implementation roadmap

## Phase 1 — completed in this starter
- FastAPI API
- React/TypeScript UI
- evidence scoring
- JD extraction starter
- historical academic association analysis
- local RAG ingestion
- Neo4j service
- dynamic assessment endpoint
- saved roadmap store
- graph-like student dashboard
- supplied DSCE KG CSVs bundled

## Phase 2 — next engineering step
1. Replace in-memory profile store with PostgreSQL/MySQL.
2. Implement JWT authentication.
3. Import all supplied CSVs into Neo4j.
4. Add proper Neo4j graph queries for:
   - student -> course -> CO -> skill
   - student -> project -> skill
   - student -> placement -> organisation
   - student -> event/publication
5. Add resume parser with text-first processing.
6. Add GitHub API ingestion.
7. Add coding-platform ingestion where an authorized API exists.
8. Add chunked embeddings and FAISS/Chroma metadata filters.
9. Add company/JD ingestion pipeline.
10. Add PYQ topic tagging.
11. Add historical company-specific similarity.
12. Add chronological validation.

## Phase 3 — multi-LLM
Use a provider abstraction:
- lightweight model: extraction, normalization, classification
- stronger model: multi-source reasoning and final roadmap
- optional second model: independent verifier

The final answer should require evidence citations internally and reject unsupported claims.

## Phase 4 — evaluation
Evaluate:
- skill extraction precision
- evidence-grounding rate
- JD skill extraction F1
- roadmap relevance judged by rubric
- historical placement retrieval precision@k
- latency per stage
- number of LLM calls per roadmap
- cache hit rate

## Performance target

Do not re-read or re-vision every resume/image for every roadmap request.

Profile ingestion should be an asynchronous one-time process:
`upload -> hash -> extract text -> normalize -> LLM extraction (cached) -> KG`

Roadmap:
`JD -> extract -> KG retrieval + RAG retrieval -> gap scoring -> small assessment -> roadmap`

This keeps repeated roadmap generation fast.
