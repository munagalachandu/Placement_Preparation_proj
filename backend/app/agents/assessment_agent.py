import re

from app.services.llm import llm
from app.services.skill_taxonomy import TAXONOMY, canonical_skill

# Skill-specific scenarios: (scenario, [4 proficiency options])
# Used when no LLM provider is configured, so questions stay concrete and
# different per skill instead of one template with the name swapped.
SCENARIOS = {
 'Go': ("building a backend service or infrastructure tool in Go",
   ["I would need guidance to write and run a basic Go program.",
    "I can write simple Go programs using structs, functions and error handling with documentation.",
    "I can build a Go service with goroutines/channels, unit tests and proper error handling independently.",
    "I can design concurrent Go systems, profile performance and explain trade-offs."]),
 'Perl': ("maintaining or automating work with Perl scripts",
   ["I would need guidance to read or modify a Perl script.",
    "I can write simple Perl scripts for text/file processing with documentation.",
    "I can maintain Perl automation, use modules/CPAN and debug scripts independently.",
    "I can refactor legacy Perl into maintainable modules and optimise it."]),
 'Python': ("building backend services or automation in Python",
   ["I would need guidance to write and debug basic Python code.",
    "I can write Python scripts and simple APIs using documentation.",
    "I can build tested Python services/automation with proper structure independently.",
    "I can design scalable Python systems, optimise performance and explain trade-offs."]),
 'Java': ("building backend services in Java",
   ["I would need guidance to write and compile basic Java code.",
    "I can write Java classes using OOP, collections and exceptions with documentation.",
    "I can build tested Java services with proper design patterns independently.",
    "I can design scalable Java systems, tune JVM performance and explain trade-offs."]),
 'Linux': ("working on Linux servers for development and deployment",
   ["I would need guidance for basic Linux commands and file operations.",
    "I can use common Linux commands, permissions and package managers with documentation.",
    "I can debug services, logs, networking and processes on Linux independently.",
    "I can administer and tune Linux systems for reliability and performance."]),
 'DevOps': ("deploying and operating services with CI/CD, monitoring and infrastructure automation",
   ["I would need guidance to deploy an application or set up a pipeline.",
    "I can follow existing CI/CD and deployment steps with documentation.",
    "I can set up CI/CD, containers, monitoring and troubleshoot deployments independently.",
    "I can design the deployment/infrastructure strategy, reliability and cost trade-offs."]),
 'Mesos': ("running distributed workloads on Apache Mesos",
   ["I have only heard of Mesos and would need a walkthrough.",
    "I understand Mesos concepts like masters, agents and frameworks at a basic level.",
    "I can deploy and debug workloads on Mesos independently.",
    "I can design resource scheduling and failure handling on Mesos at scale."]),
 'KVM/QEMU': ("running and managing virtual machines with KVM/QEMU",
   ["I have only heard of KVM/QEMU and would need a walkthrough.",
    "I understand basic virtualisation concepts and can start a VM with guidance.",
    "I can create, configure and troubleshoot KVM/QEMU virtual machines independently.",
    "I can tune VM performance, networking and storage for production workloads."]),
 'Elasticsearch': ("searching and analysing large volumes of data with Elasticsearch",
   ["I would need guidance to run a basic Elasticsearch query.",
    "I can index documents and write simple search queries with documentation.",
    "I can design mappings, aggregations and debug cluster/query issues independently.",
    "I can tune sharding, relevance and cluster performance at scale."]),
 'HBase': ("storing and querying very large datasets in HBase",
   ["I have only heard of HBase and would need a walkthrough.",
    "I understand HBase tables, row keys and column families at a basic level.",
    "I can design row keys and query HBase independently for real workloads.",
    "I can tune region splitting, compaction and performance at scale."]),
 'NoSQL': ("choosing and using NoSQL databases for large-scale data",
   ["I would need guidance on when to use NoSQL over SQL.",
    "I understand basic NoSQL types and can do simple CRUD with documentation.",
    "I can model data and query a NoSQL database independently for a real use case.",
    "I can compare NoSQL systems and design for consistency, partitioning and scale."]),
 'Aerospike': ("using Aerospike as a high-performance NoSQL database",
   ["I have only heard of Aerospike and would need a walkthrough.",
    "I understand its basic data model and can do simple operations with guidance.",
    "I can model data and query Aerospike independently.",
    "I can tune Aerospike clusters for latency and throughput at scale."]),
 'MySQL': ("working with MySQL databases in production applications",
   ["I would need guidance to write basic SQL queries.",
    "I can write SELECT, joins and simple schema changes with documentation.",
    "I can design schemas/indexes, write complex queries and debug slow queries independently.",
    "I can tune MySQL at scale, reason about execution plans and replication."]),
 'React': ("building frontend interfaces with React",
   ["I would need a walkthrough to set up and run a React app.",
    "I can build components with props/state by following examples.",
    "I can build a complete React feature with routing, API integration and state management independently.",
    "I can design frontend architecture, optimise rendering performance and justify choices."]),
 'Node.js': ("building backend services with Node.js",
   ["I would need guidance to run a basic Node.js server.",
    "I can build simple Express APIs with documentation.",
    "I can build tested Node.js services with auth, validation and database integration independently.",
    "I can design scalable Node.js systems and optimise event-loop performance."]),
 'Computer Networks': ("debugging network issues in distributed systems",
   ["I know basic terms like IP and ports but would need guidance.",
    "I understand TCP/UDP, DNS and HTTP basics and can use ping/curl with documentation.",
    "I can debug connectivity, latency and DNS/TLS issues independently.",
    "I can design network architecture and reason about load balancing and failure modes."]),
 'OOP': ("designing object-oriented code with clean class interfaces",
   ["I know terms like class and inheritance but would need guidance to apply them.",
    "I can write classes using encapsulation and inheritance in simple cases.",
    "I can design module/class interfaces using OOP principles independently.",
    "I can evaluate design alternatives and refactor large codebases for maintainability."]),
 'Design Patterns': ("applying design patterns to structure large applications",
   ["I have heard of patterns like Singleton/Factory but would need guidance.",
    "I can recognise and use a few common patterns with examples.",
    "I can choose and apply suitable patterns in real code independently.",
    "I can evaluate pattern trade-offs and refactor architecture accordingly."]),
 'Docker': ("containerising applications with Docker",
   ["I would need guidance to build and run a Docker image.",
    "I can write a basic Dockerfile and run containers with documentation.",
    "I can containerise a multi-service app with compose, volumes and networking independently.",
    "I can optimise images and design container deployment for production."]),
 'Kubernetes': ("deploying and operating services on Kubernetes",
   ["I have only heard of Kubernetes and would need a walkthrough.",
    "I understand pods/services/deployments and can apply YAML with documentation.",
    "I can deploy, scale and debug services on Kubernetes independently.",
    "I can design cluster architecture, networking and reliability at scale."]),
 'AWS': ("deploying services on AWS",
   ["I would need a walkthrough to use basic AWS services.",
    "I can use EC2/S3 basics by following documentation.",
    "I can deploy and troubleshoot a service on AWS independently.",
    "I can design secure, observable, cost-aware AWS architecture."]),
 'Machine Learning': ("building and evaluating machine learning models",
   ["I would need guidance to train a basic model.",
    "I can train standard models with scikit-learn/PyTorch using documentation.",
    "I can build, evaluate and debug ML pipelines independently.",
    "I can design experiments, handle data leakage and justify model/metric choices."]),
 'Data Structures': ("solving coding problems with the right data structures",
   ["I would need guidance to choose a data structure for a problem.",
    "I can use arrays, hashmaps, stacks/queues and basic trees with documentation.",
    "I can solve medium coding problems and analyse time/space complexity independently.",
    "I can design custom structures and optimise for large-scale constraints."]),
 'Algorithms': ("designing algorithms and analysing complexity",
   ["I would need guidance to approach an algorithmic problem.",
    "I can implement sorting/searching and basic recursion with documentation.",
    "I can solve medium problems with DP/graphs and analyse complexity independently.",
    "I can design and prove efficient algorithms for hard constraints."]),
 'System Design': ("designing scalable backend systems",
   ["I would need guidance to structure a system design answer.",
    "I understand basics like load balancers, caching and databases at a high level.",
    "I can design a scalable service with APIs, storage and caching independently.",
    "I can reason about consistency, partitioning, failure modes and cost at scale."]),
 'SQL': ("querying relational databases with SQL",
   ["I would need guidance to write basic SELECT queries.",
    "I can write joins, filtering and aggregations with documentation.",
    "I can write complex queries, design schemas/indexes and debug performance independently.",
    "I can optimise queries and schema design at scale."]),
 'REST APIs': ("designing and building REST APIs",
   ["I would need an example to create a basic endpoint.",
    "I can build simple CRUD endpoints with documentation.",
    "I can design APIs with validation, auth, errors and tests independently.",
    "I can design versioned, secure, observable APIs at scale."]),
 'Git': ("working in a team with Git",
   ["I would need guidance for basic commit/push/pull.",
    "I can commit, branch and resolve simple conflicts with guidance.",
    "I can manage branches, rebase/merge and resolve conflicts independently.",
    "I can choose branching strategies and recover from Git mistakes."]),
}



def _jd_context(skill, jd_text):
    """Pull the JD lines that mention this skill, plus the role's main work.

    Questions must be grounded in what this JD actually asks for, not in a
    generic template for the skill.
    """
    text = re.sub(r'\s+', ' ', jd_text or '')
    sentences = [s.strip(' ➢|\u200b') for s in re.split(r'➢|(?<=[.!?])\s+', text) if len(s.strip()) > 25]
    name, _ = canonical_skill(skill)
    aliases = [skill] + (TAXONOMY[name][1] if name in TAXONOMY else [])
    # Prefer the most technical mention (requirements/responsibilities),
    # not culture text that happens to contain the word (e.g. verb 'go').
    tech_words = ('expertise', 'experience', 'knowledge', 'understanding', 'develop',
                  'build', 'design', 'programming', 'language', 'stack', 'platform',
                  'database', 'cloud', 'deploy', 'code', 'awareness', 'familiarity')
    scored = []
    for sentence in sentences:
        if any(re.search(r'(?<![A-Za-z0-9+#-])' + re.escape(a) + r'(?![A-Za-z0-9+#-])', sentence, re.I)
               for a in aliases):
            low = sentence.lower()
            score = sum(2 for w in tech_words if w in low)
            score += 3 if '/' in sentence else 0
            score -= 5 if any(w in low for w in ('culture', 'colleagues', 'join us', 'attitude')) else 0
            scored.append((score, sentence))
    mention = max(scored)[1] if scored and max(scored)[0] > 0 else ''
    work = ''
    for sentence in sentences:
        low = sentence.lower()
        if any(k in low for k in ('develop and maintain', 'develop', 'responsible for',
                                  'own the', 'work on', 'developing')) and len(sentence) < 220:
            work = sentence
            break
    return mention[:220], work[:220]


# Natural, varied question wording per skill (no shared template).
PROMPTS = {
 'Go': "PhonePe's tools team builds cloud infrastructure components. If you had to build a backend service or infrastructure tool in Go, how far could you take it on your own?",
 'Perl': 'Some infrastructure automation still runs on Perl scripts. How comfortable are you reading, writing and maintaining Perl?',
 'Linux': 'This role runs on Linux servers. How well can you work on Linux for development, deployment and debugging?',
 'DevOps': 'The team owns solutions end to end, from deployment to monitoring and upkeep. How much of that DevOps work could you handle yourself?',
 'Mesos': 'The JD mentions Mesos as good to have for running distributed workloads. What is your actual level with Mesos?',
 'KVM/QEMU': 'Virtualisation with KVM/QEMU is listed as good to have here. How much have you actually worked with virtual machines?',
 'Python': 'Python is one of the core languages for this role. How strong is your Python when building backend services or automation?',
 'Java': 'Java is one of the core languages for this role. How strong is your Java for building backend services?',
 'React': 'NodeJS/React is good to have for internal tools here. How well can you build frontend interfaces with React?',
 'Node.js': 'NodeJS is good to have for internal tools here. How well can you build backend services with Node.js?',
 'MySQL': 'Basic database understanding, e.g. MySQL, is expected. How well can you work with MySQL in a real application?',
 'Elasticsearch': 'Elasticsearch is mentioned for large-scale data. How much have you used it for search or analytics?',
 'HBase': 'HBase is mentioned for very large datasets. What is your actual level with HBase?',
 'NoSQL': 'Knowledge of NoSQL databases is good to have here. How well do you understand choosing and using NoSQL?',
 'Aerospike': 'Aerospike is mentioned as a NoSQL option. How much have you worked with it?',
 'Computer Networks': 'Networking fundamentals are expected for this infrastructure role. How well can you debug network issues?',
 'OOP': 'Object-oriented design and clean module/class interfaces are expected. How strong is your OOP design?',
 'Design Patterns': 'Design patterns are mentioned for building large applications. How well can you apply them in real code?',
 'Docker': 'How well can you containerise and run applications with Docker?',
 'Kubernetes': 'How much have you deployed or operated services on Kubernetes?',
 'AWS': 'How well can you deploy and operate services on AWS?',
 'Machine Learning': 'How well can you build and evaluate machine learning models?',
 'Data Structures': 'How strong are you at choosing data structures and solving coding problems?',
 'Algorithms': 'How strong are you at designing algorithms and analysing complexity?',
 'System Design': 'How well can you design scalable backend systems?',
 'SQL': 'How well can you query relational databases with SQL?',
 'REST APIs': 'How well can you design and build REST APIs?',
 'Git': 'How comfortable are you working in a team with Git?',
}

# Concrete proficiency levels per skill category. The scenario in the prompt
# comes from the JD; these describe what the student can do in it.
_LEVELS = {
    'language': [
        'I would need step-by-step guidance to write or debug {s} code.',
        'I can write basic {s} programs/scripts using documentation.',
        'I can build and debug a practical {s} service or automation tool independently, with unit tests.',
        'I can design maintainable, scalable {s} code, optimise it and explain design trade-offs.',
    ],
    'framework': [
        'I would need a walkthrough to set up and use {s}.',
        'I can build basic features with {s} by following examples/documentation.',
        'I can build, test and debug a complete feature with {s} independently.',
        'I can design the architecture around {s}, handle performance/scaling and justify the choices.',
    ],
    'tool_platform': [
        'I have little practical experience with {s} and would need guidance.',
        'I can use {s} for basic tasks by following documentation.',
        'I can set up, operate and troubleshoot {s} independently in a real project.',
        'I can design how {s} is used across a system, including reliability, monitoring and cost.',
    ],
    'database': [
        'I would need step-by-step guidance to query or debug {s}.',
        'I can write basic queries and simple schema changes in {s}.',
        'I can design schemas/indexes, write complex queries and debug performance issues in {s}.',
        'I can tune {s} at scale, reason about execution plans, replication and data modelling trade-offs.',
    ],
    'core_cs': [
        'I know the basic terms of {s} but would need guidance to apply them.',
        'I understand the main concepts of {s} and can apply them in simple cases.',
        'I can apply {s} independently to real design/coding problems and explain my reasoning.',
        'I can evaluate alternatives in {s}, handle edge cases at scale and justify the final design.',
    ],
    'domain': [
        'I would need detailed guidance to do practical work in {s}.',
        'I understand the main concepts of {s} and can follow a guided implementation.',
        'I can build and evaluate a practical {s} solution independently.',
        'I can design the full {s} approach, compare alternatives and justify metrics and trade-offs.',
    ],
}


def _fallback_question(skill, company, role, jd_text):
    mention, work = _jd_context(skill, jd_text)
    where = f'the {role} role at {company}' if role and company else 'this role'
    scenario, options = SCENARIOS.get(skill, (None, None))
    if scenario:
        prompt = PROMPTS.get(skill) or f'How would you rate your current level in {scenario}?'
        topic = scenario[0].upper() + scenario[1:]
        return prompt, options, topic
    _, category = canonical_skill(skill)
    levels = _LEVELS.get(category or 'domain', _LEVELS['domain'])
    prompt = f'How would you rate your current level with {skill}?'
    return prompt, [level.format(s=skill) for level in levels], f'{skill} in this role'

async def make_questions(gaps, company='', role='', jd_text=''):
    candidates = [g for g in gaps if g.get('unknown') or (g.get('confidence', 0) < .55 and g.get('gap', 0) >= 1.25)]
    candidates = sorted(candidates, key=lambda g: g.get('required_importance', 1) * g.get('gap', 0), reverse=True)[:6]
    if not candidates:
        return []

    prompt = f'''Create one self-assessment question for each skill below. This measures the student's current proficiency; it is NOT a knowledge test.
Each question must be grounded in this JD: build the scenario from the JD's actual responsibilities and how the skill is used there (quote or paraphrase the relevant JD work), not a generic template. The topic must name that JD context (e.g. 'Go for cloud infrastructure tooling'), never '<skill> practical application'. Options must describe concrete abilities in that scenario. The questions must be different from one another.
Options must be exactly 4 proficiency levels in increasing order, written in first person and specific to the skill:
level 1: basic awareness, needs step-by-step guidance;
level 2: can do basic tasks with documentation/help;
level 3: can do practical tasks independently;
level 4: can design, debug, optimise and explain trade-offs.
Never write quiz-style options where one answer is correct and the others are wrong. A student who does not know the topic must still be able to answer honestly.
Return ONLY JSON: [{{"skill":"...","topic":"...","importance":0.9,"prompt":"...","options":["...","...","...","..."]}}].
Company: {company}
Role: {role}
JD: {jd_text[:12000]}
Skills needing assessment: {candidates}'''
    fallback = []
    for g in candidates:
        prompt_text, options, topic = _fallback_question(g['skill'], company, role, jd_text)
        fallback.append({'skill':g['skill'],'topic':topic,'importance':g.get('required_importance',1),'prompt':prompt_text,'options':options})
    result = await llm.json(prompt, fallback, process='assessment-questions')
    if not isinstance(result, list):
        return fallback
    # Keep only safe, usable question objects and fall back per skill if needed.
    by_skill = {x['skill'].lower(): x for x in fallback}
    candidate_skills = {g['skill'].lower() for g in candidates}
    out=[]
    for item in result:
        if not isinstance(item, dict) or not item.get('skill') or not item.get('prompt') or not isinstance(item.get('options'), list) or len(item['options']) != 4:
            continue
        if str(item['skill']).lower() not in candidate_skills:
            continue
        item['options'] = [str(x) for x in item['options']]
        out.append(item)
    existing = {x['skill'].lower() for x in out}
    for f in fallback:
        if f['skill'].lower() not in existing:
            out.append(f)
    return out[:6]
