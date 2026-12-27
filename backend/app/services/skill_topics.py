"""Sub-topics per skill, ordered foundation -> core -> advanced.

A roadmap skill on its own ("Machine Learning, 14h") is not actionable.
Each skill breaks into topics the student can pick from and tick off,
starting from basics (libraries, syntax) up to advanced areas.
Skills without a curated list fall back to a category-based breakdown.
"""

from app.services.skill_taxonomy import canonical_skill

# skill -> [(level, [topics])]
TOPICS = {
    'Machine Learning': [
        ('foundation', ['NumPy & Pandas basics', 'Data cleaning and EDA', 'Train/test split', 'Overfitting vs underfitting']),
        ('core', ['Regression', 'Classification', 'Decision trees & random forests', 'Clustering (K-Means)', 'Model evaluation metrics']),
        ('advanced', ['Gradient boosting (XGBoost/LightGBM)', 'Feature engineering', 'Hyperparameter tuning', 'Dimensionality reduction (PCA)', 'Model deployment']),
    ],
    'Deep Learning': [
        ('foundation', ['Neural network basics', 'Activation functions', 'Backpropagation', 'Loss functions']),
        ('core', ['CNNs for images', 'RNNs/LSTMs for sequences', 'Regularisation (dropout, batch norm)', 'Transfer learning']),
        ('advanced', ['Transformers & attention', 'GANs / diffusion models', 'Model optimisation & quantisation']),
    ],
    'Python': [
        ('foundation', ['Syntax, types, control flow', 'Functions and modules', 'Lists, dicts, sets', 'File handling']),
        ('core', ['OOP in Python', 'Decorators and generators', 'Virtual environments & pip', 'Error handling and logging']),
        ('advanced', ['Asyncio', 'Type hints & dataclasses', 'Testing with pytest', 'Performance profiling']),
    ],
    'Java': [
        ('foundation', ['Syntax and data types', 'OOP: classes, inheritance, interfaces', 'Collections framework']),
        ('core', ['Exception handling', 'Generics', 'Streams and lambdas', 'Multithreading basics']),
        ('advanced', ['JVM memory & GC', 'Concurrency utilities', 'Design patterns in Java']),
    ],
    'JavaScript': [
        ('foundation', ['Variables, functions, arrays/objects', 'DOM manipulation', 'ES6+ syntax']),
        ('core', ['Promises and async/await', 'Fetch API', 'Modules', 'Closures and this']),
        ('advanced', ['Event loop internals', 'Performance optimisation', 'TypeScript migration']),
    ],
    'React': [
        ('foundation', ['Components and JSX', 'Props and state', 'Lists and conditional rendering']),
        ('core', ['Hooks (useState, useEffect)', 'Forms and validation', 'Routing', 'API data fetching']),
        ('advanced', ['Context / state management', 'Memoisation and performance', 'Testing components']),
    ],
    'Node.js': [
        ('foundation', ['Runtime and modules', 'npm and package.json', 'File system and HTTP basics']),
        ('core', ['Express APIs', 'Middleware', 'Authentication (JWT)', 'Database integration']),
        ('advanced', ['Streams and buffers', 'Clustering and scaling', 'Error handling in production']),
    ],
    'SQL': [
        ('foundation', ['SELECT, WHERE, ORDER BY', 'Joins', 'GROUP BY and aggregates']),
        ('core', ['Subqueries and CTEs', 'Window functions', 'Indexes', 'Transactions']),
        ('advanced', ['Query optimisation', 'Normalisation and schema design', 'Stored procedures']),
    ],
    'MySQL': [
        ('foundation', ['Tables, keys, CRUD', 'Joins and aggregates', 'Basic indexing']),
        ('core', ['Transactions and isolation', 'EXPLAIN and slow queries', 'Backup and restore']),
        ('advanced', ['Replication', 'Sharding basics', 'Performance tuning']),
    ],
    'Go': [
        ('foundation', ['Syntax, types, functions', 'Structs and interfaces', 'Error handling']),
        ('core', ['Goroutines and channels', 'HTTP server', 'Modules and packages']),
        ('advanced', ['Context and cancellation', 'Profiling (pprof)', 'Concurrency patterns']),
    ],
    'Linux': [
        ('foundation', ['File system and permissions', 'Common commands', 'Shell scripting basics']),
        ('core', ['Processes and systemd', 'Networking tools (ss, curl, dig)', 'Log debugging (journalctl)']),
        ('advanced', ['Performance analysis (top, iostat)', 'Kernel basics', 'Automation with cron/systemd timers']),
    ],
    'DevOps': [
        ('foundation', ['Git workflows', 'Linux administration', 'CI basics']),
        ('core', ['Docker', 'CI/CD pipelines', 'Monitoring and logging']),
        ('advanced', ['Kubernetes', 'Infrastructure as code (Terraform)', 'SRE practices']),
    ],
    'Docker': [
        ('foundation', ['Images and containers', 'Dockerfile', 'Volumes and ports']),
        ('core', ['Docker Compose', 'Networking', 'Multi-stage builds']),
        ('advanced', ['Image optimisation', 'Security best practices', 'Orchestration basics']),
    ],
    'Kubernetes': [
        ('foundation', ['Pods, deployments, services', 'kubectl basics', 'ConfigMaps and secrets']),
        ('core', ['Ingress', 'Scaling and rollouts', 'Helm charts']),
        ('advanced', ['RBAC', 'Operators', 'Cluster troubleshooting']),
    ],
    'Data Structures': [
        ('foundation', ['Arrays and strings', 'Linked lists', 'Stacks and queues']),
        ('core', ['Trees and BST', 'Hashing', 'Heaps', 'Graphs (BFS/DFS)']),
        ('advanced', ['Dynamic programming', 'Trie and segment tree', 'Union-find']),
    ],
    'Algorithms': [
        ('foundation', ['Sorting and searching', 'Recursion', 'Two pointers / sliding window']),
        ('core', ['Greedy', 'Divide and conquer', 'Graph algorithms']),
        ('advanced', ['Dynamic programming patterns', 'Backtracking', 'Bit manipulation']),
    ],
    'REST APIs': [
        ('foundation', ['HTTP methods and status codes', 'JSON payloads', 'CRUD endpoints']),
        ('core', ['Authentication and authorisation', 'Pagination and filtering', 'Error handling', 'API versioning']),
        ('advanced', ['Rate limiting', 'Caching', 'API documentation (OpenAPI)']),
    ],
    'Git': [
        ('foundation', ['Clone, add, commit, push', 'Branching and merging', 'Pull requests']),
        ('core', ['Rebase and cherry-pick', 'Resolving conflicts', 'Git stash and reset']),
        ('advanced', ['Git hooks', 'Monorepo workflows', 'CI integration']),
    ],
    'Computer Networks': [
        ('foundation', ['OSI/TCP-IP layers', 'IP addressing and subnetting', 'DNS, DHCP']),
        ('core', ['TCP vs UDP', 'HTTP/HTTPS and TLS', 'Routing and switching']),
        ('advanced', ['Load balancing', 'Network troubleshooting', 'VPNs and firewalls']),
    ],
    'Operating Systems': [
        ('foundation', ['Processes vs threads', 'CPU scheduling', 'Memory management basics']),
        ('core', ['Deadlocks', 'Paging and virtual memory', 'File systems']),
        ('advanced', ['Synchronisation primitives', 'Kernel vs user space', 'IPC mechanisms']),
    ],
    'DBMS': [
        ('foundation', ['ER model', 'Relational model and keys', 'SQL basics']),
        ('core', ['Normalisation', 'Transactions and ACID', 'Indexing (B-trees)']),
        ('advanced', ['Concurrency control', 'Query processing', 'NoSQL trade-offs']),
    ],
    'NoSQL': [
        ('foundation', ['Document vs key-value vs column stores', 'When to use NoSQL']),
        ('core', ['MongoDB CRUD and aggregation', 'Data modelling for NoSQL']),
        ('advanced', ['Sharding and replication', 'Consistency models (CAP)']),
    ],
    'MongoDB': [
        ('foundation', ['Documents and collections', 'CRUD operations', 'Query operators']),
        ('core', ['Aggregation pipeline', 'Indexes', 'Schema design']),
        ('advanced', ['Replication', 'Sharding', 'Transactions']),
    ],
    'FastAPI': [
        ('foundation', ['Routes and path/query params', 'Pydantic models', 'Running with uvicorn']),
        ('core', ['Dependency injection', 'Authentication', 'Database integration', 'Background tasks']),
        ('advanced', ['Async endpoints', 'Testing with TestClient', 'Deployment']),
    ],
    'PyTorch': [
        ('foundation', ['Tensors and autograd', 'Building a simple network', 'Training loop']),
        ('core', ['CNNs / RNNs in PyTorch', 'DataLoader and datasets', 'GPU training']),
        ('advanced', ['Custom layers/losses', 'Distributed training', 'Model export (ONNX)']),
    ],
    'TensorFlow': [
        ('foundation', ['Tensors and Keras basics', 'Sequential models', 'Training and evaluation']),
        ('core', ['CNNs with Keras', 'Callbacks and checkpoints', 'Data pipelines']),
        ('advanced', ['Custom training loops', 'TF Serving / TFLite']),
    ],
    'Computer Vision': [
        ('foundation', ['Image basics with OpenCV', 'Filtering and edge detection', 'Colour spaces']),
        ('core', ['Object detection (YOLO)', 'Segmentation', 'Face/pose landmarks (MediaPipe)']),
        ('advanced', ['Vision transformers', 'Real-time optimisation', '3D vision basics']),
    ],
    'NLP': [
        ('foundation', ['Tokenisation', 'TF-IDF and embeddings', 'Text classification']),
        ('core', ['Word2Vec / GloVe', 'Sequence models', 'Transformers and BERT']),
        ('advanced', ['LLM fine-tuning', 'RAG pipelines', 'Evaluation of NLP systems']),
    ],
    'LLMs': [
        ('foundation', ['How transformers work', 'Prompting basics', 'Tokens and context windows']),
        ('core', ['RAG with embeddings', 'Function/tool calling', 'Fine-tuning basics']),
        ('advanced', ['Agents and orchestration', 'Evaluation and guardrails', 'Serving and cost optimisation']),
    ],
    'RAG': [
        ('foundation', ['Chunking documents', 'Embeddings', 'Vector search basics']),
        ('core', ['Retrieval evaluation', 'Hybrid search', 'Reranking']),
        ('advanced', ['Agentic RAG', 'Graph RAG', 'Production observability']),
    ],
    'System Design': [
        ('foundation', ['Client-server basics', 'Databases: SQL vs NoSQL', 'Caching basics']),
        ('core', ['Load balancing', 'Scaling reads/writes', 'Message queues', 'CDNs']),
        ('advanced', ['Consistency and CAP', 'Designing for failure', 'Capacity estimation']),
    ],
    'OOP': [
        ('foundation', ['Classes and objects', 'Encapsulation', 'Inheritance']),
        ('core', ['Polymorphism', 'Abstraction and interfaces', 'Composition vs inheritance']),
        ('advanced', ['SOLID principles', 'Design patterns']),
    ],
    'Design Patterns': [
        ('foundation', ['Singleton, Factory', 'Observer']),
        ('core', ['Strategy, Adapter, Decorator', 'MVC']),
        ('advanced', ['Choosing patterns in real systems', 'Anti-patterns']),
    ],
    'Perl': [
        ('foundation', ['Syntax, scalars/arrays/hashes', 'Regular expressions', 'File handling']),
        ('core', ['Subroutines and modules', 'Text processing scripts', 'CPAN modules']),
        ('advanced', ['OO Perl', 'Automation scripts for infra']),
    ],
    'Mesos': [
        ('foundation', ['Masters and agents', 'Frameworks and tasks', 'Resource offers']),
        ('core', ['Marathon / Chronos', 'Fault tolerance', 'Networking in Mesos']),
        ('advanced', ['Custom schedulers', 'Mesos in production']),
    ],
    'Elasticsearch': [
        ('foundation', ['Indices and documents', 'Basic queries', 'Mappings']),
        ('core', ['Aggregations', 'Analysers and tokenisers', 'Relevance tuning']),
        ('advanced', ['Cluster scaling', 'Index lifecycle management']),
    ],
    'HBase': [
        ('foundation', ['Column-family model', 'Row keys', 'Basic CRUD via shell']),
        ('core', ['Region servers', 'Compaction', 'Schema design for access patterns']),
        ('advanced', ['Hotspotting avoidance', 'HBase vs Cassandra trade-offs']),
    ],
    'KVM/QEMU': [
        ('foundation', ['Virtualisation concepts', 'Creating a VM', 'Networking modes']),
        ('core', ['Snapshots and cloning', 'Resource allocation', 'libvirt/virsh']),
        ('advanced', ['Live migration', 'Performance tuning']),
    ],
}

_CATEGORY_FALLBACK = {
    'language': [('foundation', ['Syntax and core types', 'Control flow and functions']),
                 ('core', ['Standard library essentials', 'Error handling', 'OOP/idiomatic patterns']),
                 ('advanced', ['Concurrency', 'Testing and tooling', 'Performance basics'])],
    'framework': [('foundation', ['Setup and project structure', 'Core concepts']),
                  ('core', ['Building a small app', 'Data handling and APIs']),
                  ('advanced', ['Testing', 'Deployment', 'Performance optimisation'])],
    'tool_platform': [('foundation', ['Installation and basic commands', 'Core concepts']),
                      ('core', ['Everyday workflows', 'Configuration']),
                      ('advanced', ['Automation', 'Troubleshooting in production'])],
    'database': [('foundation', ['Data model and basic queries', 'CRUD operations']),
                 ('core', ['Indexing', 'Transactions/consistency']),
                 ('advanced', ['Scaling', 'Performance tuning'])],
    'core_cs': [('foundation', ['Core definitions', 'Basic problem types']),
                ('core', ['Standard algorithms/techniques', 'Interview-style problems']),
                ('advanced', ['Trade-offs and edge cases', 'System-level applications'])],
    'domain': [('foundation', ['Key concepts and terminology', 'Hands-on basics']),
               ('core', ['Standard techniques', 'Building a small project']),
               ('advanced', ['Evaluation', 'Production considerations'])],
}


def topics_for(skill):
    """Ordered [{level, topics}] for a skill; category fallback if uncurated."""
    groups = TOPICS.get(skill)
    if groups is None:
        _, category = canonical_skill(skill)
        groups = _CATEGORY_FALLBACK.get(category or 'domain', _CATEGORY_FALLBACK['domain'])
    return [{'level': level, 'topics': list(topics)} for level, topics in groups]
