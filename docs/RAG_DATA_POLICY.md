# What should go into RAG?

## High priority
### 1. Job descriptions
Store:
- company
- role
- date
- JD text
- source URL/file
- salary/stipend if explicitly present

### 2. Company information
Store verified:
- company overview
- role families
- technology stack
- hiring process
- official career information

### 3. Interview questions
Prefer source + date + role + confidence.

### 4. PYQs
Store:
- subject
- topic
- difficulty if explicitly available
- year
- source
- question

### 5. Curriculum
Course title, syllabus and course outcomes are useful because they can connect academic evidence to concepts/skills.

## Structured/KG first, not RAG first
Student:
- marks
- SGPA/CGPA
- placement
- project membership
- events
- publications

These are structured facts. Keep them in Neo4j/SQL and retrieve them with queries.

## Hybrid retrieval
For a roadmap request:
1. SQL/KG retrieves current student facts.
2. KG retrieves related skills/projects/courses.
3. Vector RAG retrieves relevant JD/company/PYQ documents.
4. Agents combine the evidence.
5. Final LLM receives only the small evidence package required for reasoning.
