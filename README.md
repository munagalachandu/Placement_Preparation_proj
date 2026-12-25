# DSCE Placement Intelligence AI — Final Full Stack

A local-first personalized placement preparation system with **persistent competency evidence, resume parsing, GitHub + LeetCode integrations, hybrid RAG, company/interview web collection, Neo4j reasoning, PYQ/interview retrieval, historical DSCE signals, and NVIDIA → Groq → Gemini fallback routing**.

## Architecture

React + TypeScript → FastAPI → MongoDB + Neo4j + local RAG → multi-agent orchestration → NVIDIA NIM / Groq / Gemini.

The system keeps a student's core profile independent of any one job description. A target role produces a temporary skill-gap analysis, targeted uncertainty assessment, and versioned roadmap.

## Fully implemented in this version

- Premium dark placement-intelligence UI
- JWT authentication and local MongoDB persistence
- Persistent student competency profile
- Evidence-weighted competency scoring and confidence
- PDF/DOCX/TXT resume parsing with LLM extraction + deterministic skill supplement
- Resume evidence automatically added to profile, MongoDB and local RAG
- GitHub REST integration: profile, repositories, stars/forks, language evidence
- LeetCode GraphQL integration: accepted-problem stats and contest data
- Multi-provider LLM router: NVIDIA NIM → Groq → Gemini
- JD skill extraction + normalization
- Unknown/low-confidence skill assessment
- Roadmap generation and regeneration/version history
- Local hybrid RAG: chunking, TF-IDF retrieval, metadata filters, persistent index
- Public company/JD/interview URL collection using HTTP + BeautifulSoup
- Local RAG retrieval for company/interview/PYQ preparation context
- Bundled DSCE historical CSV data indexed into RAG
- Neo4j student graph traversal and multi-hop skill reasoning endpoint
- Dashboard, profile ingestion, company intelligence, roadmap and history screens

## Run locally

### 1. MongoDB

Run MongoDB Server on Windows and connect Compass to:

```text
mongodb://localhost:27017
```

### 2. Backend

```powershell
cd backend
python -m venv venv
venv\\Scripts\\activate
pip install -r requirements.txt
copy .env.example .env
```

Add your API keys to `.env` only. Never put them in React.

```powershell
uvicorn app.main:app --reload
```

Open:

```text
http://localhost:8000/docs
```

### 3. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

## Integrations

### GitHub

Add your public GitHub URL under **My Profile**, then click **Sync**. A GitHub token is optional; `GITHUB_TOKEN` can be used for authenticated access and higher API limits.

### LeetCode

Add your public LeetCode profile URL and click **Sync**. The backend queries the public GraphQL profile data and converts accepted-problem activity into evidence.

### Company / interview / PYQ collection

In **Build Roadmap**, add public careers/JD/interview URLs. In **Intelligence**, you can also paste URLs directly. The backend fetches, cleans, chunks and indexes them locally.

### RAG search

The local RAG index persists at `backend/rag_corpus/index.json`. It supports metadata-aware retrieval and is used during roadmap generation.

### Neo4j

Neo4j is optional for the application to boot. If configured, `/api/neo4j/reason` performs multi-hop student-to-skill graph traversal. The bundled historical CSVs remain available under `backend/data`.

## Important design rules

- No evidence is not treated as a zero competency.
- Resume claims are evidence, not absolute truth.
- Roadmap preferences belong to the roadmap/version, not the persistent student profile.
- Historical placement data is contextual evidence, not a placement guarantee.
- Raw resume files are kept in `uploads`; MongoDB stores metadata and parsed facts.
- API keys stay server-side in `.env`.
