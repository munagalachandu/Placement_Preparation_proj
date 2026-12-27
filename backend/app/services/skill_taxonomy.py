"""Technical skill taxonomy: canonical names, aliases and categories.

Only concrete technical skills belong in the system, because every skill
must be backed by evidence (GitHub, resume, projects, coding profiles).
Soft skills and vague process phrases have no evidence source, so they are
never extracted, scored or assessed.
"""

TECHNICAL_CATEGORIES = {
    'language', 'framework', 'tool_platform', 'database', 'core_cs', 'domain',
}

# canonical name -> (category, [aliases])
TAXONOMY = {
    # languages
    'Python': ('language', []), 'Java': ('language', []),
    'JavaScript': ('language', ['js']), 'TypeScript': ('language', ['ts']),
    'C++': ('language', ['cpp', 'c plus plus']), 'C': ('language', []),
    'C#': ('language', ['csharp']), 'Go': ('language', ['golang']),
    'Rust': ('language', []), 'Kotlin': ('language', []),
    'Swift': ('language', []), 'PHP': ('language', []),
    'Ruby': ('language', []), 'Scala': ('language', []),
    'Perl': ('language', []), 'R': ('language', []),
    'Dart': ('language', []), 'HTML': ('language', ['html5']),
    'CSS': ('language', ['css3']), 'SQL': ('language', []),
    'Bash': ('language', ['shell scripting']),
    # frameworks / libraries
    'React': ('framework', ['react.js', 'reactjs']),
    'Angular': ('framework', []), 'Vue.js': ('framework', ['vue']),
    'Node.js': ('framework', ['nodejs', 'node', 'node js']),
    'Express': ('framework', ['express.js']),
    'Next.js': ('framework', ['nextjs']),
    'FastAPI': ('framework', []), 'Flask': ('framework', []),
    'Django': ('framework', []), 'Spring Boot': ('framework', ['spring']),
    'TensorFlow': ('framework', []), 'PyTorch': ('framework', []),
    'scikit-learn': ('framework', ['sklearn']),
    'Pandas': ('framework', []), 'NumPy': ('framework', []),
    'OpenCV': ('framework', []), 'LangChain': ('framework', []),
    'LangGraph': ('framework', []), 'Flutter': ('framework', []),
    'React Native': ('framework', []), 'Tailwind CSS': ('framework', ['tailwind']),
    'Selenium': ('framework', []), 'Playwright': ('framework', []),
    'Pytest': ('framework', ['pytest']),
    # tools / platforms
    'Git': ('tool_platform', []), 'GitHub': ('tool_platform', []),
    'Docker': ('tool_platform', []), 'Kubernetes': ('tool_platform', ['k8s']),
    'AWS': ('tool_platform', ['amazon web services']),
    'Azure': ('tool_platform', ['microsoft azure']),
    'GCP': ('tool_platform', ['google cloud', 'google cloud platform']),
    'Linux': ('tool_platform', []), 'CI/CD': ('tool_platform', ['ci cd', 'cicd']),
    'DevOps': ('tool_platform', []), 'Jenkins': ('tool_platform', []),
    'Kafka': ('tool_platform', []), 'Redis': ('tool_platform', []),
    'REST APIs': ('tool_platform', ['rest api', 'rest', 'restful apis']),
    'GraphQL': ('tool_platform', []), 'Power BI': ('tool_platform', ['powerbi']),
    'Excel': ('tool_platform', []), 'Figma': ('tool_platform', []),
    'Firebase': ('tool_platform', []), 'Supabase': ('tool_platform', []),
    'Mesos': ('tool_platform', []), 'KVM/QEMU': ('tool_platform', ['kvm', 'qemu']),
    'Elasticsearch': ('tool_platform', []), 'HBase': ('database', []),
    'NoSQL': ('database', []), 'Aerospike': ('database', []),
    # databases
    'MySQL': ('database', []), 'PostgreSQL': ('database', ['postgres']),
    'MongoDB': ('database', ['mongo']), 'SQLite': ('database', []),
    'Neo4j': ('database', []), 'FAISS': ('database', []),
    'ChromaDB': ('database', ['chroma']),
    # core CS
    'Data Structures': ('core_cs', ['dsa', 'data structures and algorithms']),
    'Algorithms': ('core_cs', []), 'System Design': ('core_cs', []),
    'Operating Systems': ('core_cs', ['os']),
    'Computer Networks': ('core_cs', ['networking', 'networks']),
    'DBMS': ('core_cs', ['database management systems']),
    'OOP': ('core_cs', ['object oriented programming', 'oops', 'object-oriented design', 'object oriented design']),
    'Design Patterns': ('core_cs', []),
    'Testing': ('core_cs', ['unit testing', 'software testing']),
    'Compiler Design': ('core_cs', []),
    # domain
    'Machine Learning': ('domain', ['ml']),
    'Deep Learning': ('domain', ['dl']),
    'NLP': ('domain', ['natural language processing']),
    'Computer Vision': ('domain', ['cv']),
    'Generative AI': ('domain', ['genai', 'gen ai']),
    'LLMs': ('domain', ['llm', 'large language models']),
    'RAG': ('domain', ['retrieval augmented generation']),
    'Data Analysis': ('domain', []), 'Data Science': ('domain', []),
    'Android Development': ('domain', ['android']),
    'Web Development': ('domain', []),
    'Full Stack Development': ('domain', ['full stack', 'fullstack']),
    'Backend Development': ('domain', ['backend']),
    'Frontend Development': ('domain', ['frontend']),
    'MERN Stack': ('domain', ['mern']),
    'Cybersecurity': ('domain', ['security']),
    'Blockchain': ('domain', []), 'IoT': ('domain', ['internet of things']),
    'Embedded Systems': ('domain', ['embedded']),
}

_ALIAS = {}
for _name, (_cat, _aliases) in TAXONOMY.items():
    _ALIAS[_name.lower()] = _name
    for _a in _aliases:
        _ALIAS[_a.lower()] = _name


def canonical_skill(value):
    """Return (canonical_name, category) if the skill is in the taxonomy."""
    raw = ' '.join(str(value or '').strip().split())
    name = _ALIAS.get(raw.lower())
    if name:
        return name, TAXONOMY[name][0]
    return None, None


def validate_requirements(items):
    """Keep only concrete technical skills, canonicalised and de-duplicated.

    A skill survives if it is in the taxonomy, or if the extractor
    classified it into a technical category (genuinely new technology).
    Soft skills and vague process phrases are dropped by category,
    never by name.
    """
    out, seen = [], set()
    for item in items or []:
        if not isinstance(item, dict):
            continue
        name, category = canonical_skill(item.get('skill'))
        if not name:
            claimed = str(item.get('category') or '').strip().lower()
            if claimed not in TECHNICAL_CATEGORIES:
                continue
            name = ' '.join(str(item.get('skill') or '').strip().split())
            category = claimed
            if not name:
                continue
        if name.lower() in seen:
            continue
        seen.add(name.lower())
        try:
            importance = float(item.get('importance', 1.0))
        except (TypeError, ValueError):
            importance = 1.0
        out.append({'skill': name, 'category': category,
                    'importance': max(0.0, min(1.0, importance))})
    return out
