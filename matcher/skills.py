"""Skill dictionary and extraction.

I went with a curated dictionary + regex instead of asking an LLM to "find the
skills". It's deterministic (same input -> same score), explainable (every match
points at a line of text) and it works with no API key. The trade-off is that a
skill not in the dictionary is invisible, which is why the app lets the recruiter
add extra skills by hand.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Exact:
    """An alias that must match case-sensitively (e.g. 'Go' vs the verb 'go')."""
    pattern: str


# canonical name -> (category, aliases). The canonical name itself is always an alias.
SKILLS: dict[str, tuple[str, list]] = {
    # Languages
    "Python": ("Languages", ["python3"]),
    "Java": ("Languages", ["core java", "java 8", "java 11", "java 17"]),
    "JavaScript": ("Languages", ["js", "es6", "ecmascript"]),
    "TypeScript": ("Languages", []),
    "Go": ("Languages", ["golang", Exact(r"Go(?![\-/]|\s+(?:to|through|ahead|live|back|over|beyond)\b)")]),
    "C++": ("Languages", ["cpp"]),
    "C#": ("Languages", ["c sharp", "csharp"]),
    "Rust": ("Languages", []),
    "Kotlin": ("Languages", []),
    "Swift": ("Languages", [Exact(r"Swift")]),
    "Scala": ("Languages", []),
    "Ruby": ("Languages", []),
    "PHP": ("Languages", []),
    "R": ("Languages", [Exact(r"R(?![&'.])"), "r programming", "rstudio"]),
    "Bash": ("Languages", ["shell scripting", "shell script", "bash scripting"]),
    "SQL": ("Languages", ["t-sql", "pl/sql", "plsql"]),
    # Frontend
    "React": ("Frontend", ["react.js", "reactjs", Exact(r"React")]),
    "Angular": ("Frontend", ["angularjs", "angular.js"]),
    "Vue.js": ("Frontend", ["vue", "vuejs"]),
    "Next.js": ("Frontend", ["nextjs"]),
    "Redux": ("Frontend", []),
    "HTML": ("Frontend", ["html5"]),
    "CSS": ("Frontend", ["css3", "scss", "sass"]),
    "Tailwind CSS": ("Frontend", ["tailwind"]),
    # Backend
    "Node.js": ("Backend", ["nodejs", Exact(r"Node")]),
    "Express.js": ("Backend", ["expressjs", Exact(r"Express(?:\.js)?")]),
    "Django": ("Backend", ["django rest framework", "drf"]),
    "Flask": ("Backend", []),
    "FastAPI": ("Backend", ["fast api"]),
    "Spring Boot": ("Backend", ["springboot", "spring framework", "spring mvc"]),
    ".NET": ("Backend", ["dotnet", "asp.net", ".net core"]),
    "REST APIs": ("Backend", [Exact(r"REST"), "restful", "rest api", "rest apis", "rest services"]),
    "GraphQL": ("Backend", []),
    "gRPC": ("Backend", []),
    "Microservices": ("Backend", ["microservice", "micro-services", "microservices architecture"]),
    "Kafka": ("Backend", ["apache kafka"]),
    "RabbitMQ": ("Backend", []),
    "Celery": ("Backend", []),
    # Databases
    "PostgreSQL": ("Databases", ["postgres", "postgresql", "psql"]),
    "MySQL": ("Databases", []),
    "SQL Server": ("Databases", ["mssql", "ms sql", "microsoft sql server"]),
    "Oracle DB": ("Databases", ["oracle database", "oracle db", "oracle 19c"]),
    "SQLite": ("Databases", []),
    "MongoDB": ("Databases", ["mongo"]),
    "Redis": ("Databases", []),
    "Elasticsearch": ("Databases", ["elastic search", "elk", "opensearch"]),
    "DynamoDB": ("Databases", ["dynamo db"]),
    "Cassandra": ("Databases", []),
    # Cloud / DevOps
    "AWS": ("Cloud & DevOps", ["amazon web services", "ec2", "s3", "aws lambda"]),
    "Azure": ("Cloud & DevOps", ["microsoft azure"]),
    "GCP": ("Cloud & DevOps", ["google cloud", "google cloud platform"]),
    "Docker": ("Cloud & DevOps", ["containerization", "containerisation", "dockerfile"]),
    "Kubernetes": ("Cloud & DevOps", ["k8s", "eks", "aks", "gke", "helm"]),
    "Terraform": ("Cloud & DevOps", ["iac", "infrastructure as code"]),
    "CloudFormation": ("Cloud & DevOps", []),
    "Ansible": ("Cloud & DevOps", []),
    "CI/CD": ("Cloud & DevOps", ["ci / cd", "ci-cd", "continuous integration", "continuous delivery", "continuous deployment"]),
    "Jenkins": ("Cloud & DevOps", []),
    "GitHub Actions": ("Cloud & DevOps", ["gh actions"]),
    "GitLab CI": ("Cloud & DevOps", ["gitlab ci/cd", "gitlab-ci"]),
    "Linux": ("Cloud & DevOps", ["unix", "ubuntu", "centos", "rhel"]),
    "Prometheus": ("Cloud & DevOps", []),
    "Grafana": ("Cloud & DevOps", []),
    "Datadog": ("Cloud & DevOps", []),
    # Data & ML
    "Pandas": ("Data & ML", []),
    "NumPy": ("Data & ML", []),
    "Machine Learning": ("Data & ML", ["ml", "machine-learning"]),
    "Deep Learning": ("Data & ML", ["neural networks", "neural network"]),
    "scikit-learn": ("Data & ML", ["sklearn", "scikit learn"]),
    "PyTorch": ("Data & ML", ["torch"]),
    "TensorFlow": ("Data & ML", ["keras", "tf2"]),
    "NLP": ("Data & ML", ["natural language processing"]),
    "LLMs": ("Data & ML", ["llm", "large language models", "large language model", "gpt", "genai", "generative ai", "gen ai"]),
    "Prompt Engineering": ("Data & ML", ["prompting"]),
    "RAG": ("Data & ML", ["retrieval augmented generation", "retrieval-augmented generation"]),
    "LangChain": ("Data & ML", ["langgraph", "llamaindex"]),
    "Hugging Face": ("Data & ML", ["huggingface", "transformers library"]),
    "Vector Databases": ("Data & ML", ["vector db", "vector database", "pinecone", "faiss", "chromadb", "weaviate", "pgvector"]),
    "Computer Vision": ("Data & ML", ["opencv"]),
    "Statistics": ("Data & ML", ["statistical analysis", "hypothesis testing", "a/b testing", "a/b test",
                                 "a/b tests", "regression analysis"]),
    "Apache Spark": ("Data & ML", ["spark", "pyspark"]),
    "Airflow": ("Data & ML", ["apache airflow"]),
    "dbt": ("Data & ML", []),
    "ETL": ("Data & ML", ["elt", "data pipelines", "data pipeline"]),
    "Snowflake": ("Data & ML", []),
    "BigQuery": ("Data & ML", ["big query"]),
    "Redshift": ("Data & ML", []),
    "Databricks": ("Data & ML", []),
    "Tableau": ("Data & ML", []),
    "Power BI": ("Data & ML", ["powerbi"]),
    "Looker": ("Data & ML", []),
    "Excel": ("Data & ML", [Exact(r"(?:MS |Microsoft |Advanced )?Excel"), "vlookup", "pivot tables"]),
    "Streamlit": ("Data & ML", []),
    # Practices & tools
    "Git": ("Practices & Tools", ["github", "gitlab", "bitbucket", "version control"]),
    "Unit Testing": ("Practices & Tools", ["pytest", "junit", "jest", "unittest", "test automation", "tdd", "test-driven"]),
    "System Design": ("Practices & Tools", ["distributed systems", "scalable systems", "high-level design", "low-level design"]),
    "Data Structures & Algorithms": ("Practices & Tools", ["data structures", "algorithms", "dsa"]),
    "Agile": ("Practices & Tools", ["scrum", "kanban", "sprint planning"]),
    "Jira": ("Practices & Tools", []),
    "API Integration": ("Practices & Tools", ["third-party apis", "third party apis", "webhooks", "integrations"]),
    "OAuth": ("Practices & Tools", ["oauth2", "oauth 2.0", "sso", "saml", "jwt"]),
    "Postman": ("Practices & Tools", []),
    "Customer-facing": ("Practices & Tools", ["client-facing", "client facing", "customer facing", "stakeholder management",
                                           "customer success", "client stakeholders", "client calls", "customer calls",
                                           "discovery calls", "customer onboarding", "client onboarding"]),
}

# If a resume shows the key, it implicitly shows the values too
# (nobody writes production PostgreSQL without knowing SQL).
IMPLIES: dict[str, list[str]] = {
    "PostgreSQL": ["SQL"],
    "MySQL": ["SQL"],
    "SQL Server": ["SQL"],
    "Oracle DB": ["SQL"],
    "SQLite": ["SQL"],
    "Snowflake": ["SQL"],
    "BigQuery": ["SQL"],
    "Redshift": ["SQL"],
    "Django": ["Python"],
    "Flask": ["Python"],
    "FastAPI": ["Python", "REST APIs"],
    "Pandas": ["Python"],
    "PyTorch": ["Deep Learning", "Python"],
    "TensorFlow": ["Deep Learning"],
    "Deep Learning": ["Machine Learning"],
    "scikit-learn": ["Machine Learning", "Python"],
    "NLP": ["Machine Learning"],
    "Spring Boot": ["Java"],
    "Next.js": ["React"],
    "Express.js": ["Node.js", "REST APIs"],
    "Node.js": ["JavaScript"],
    "TypeScript": ["JavaScript"],
    "React": ["JavaScript"],
    "Kubernetes": ["Docker"],
    "Jenkins": ["CI/CD"],
    "GitHub Actions": ["CI/CD"],
    "GitLab CI": ["CI/CD"],
    "RAG": ["LLMs"],
    "LangChain": ["LLMs"],
}

# Different tool, same job. Not counted as a match, but shown next to a gap and
# used to write a better screening question ("you've used AWS, how about GCP?").
ADJACENT_GROUPS: list[set[str]] = [
    {"AWS", "Azure", "GCP"},
    {"React", "Angular", "Vue.js"},
    {"PostgreSQL", "MySQL", "SQL Server", "Oracle DB"},
    {"MongoDB", "DynamoDB", "Cassandra"},
    {"Kafka", "RabbitMQ"},
    {"Jenkins", "GitHub Actions", "GitLab CI"},
    {"Terraform", "CloudFormation", "Ansible"},
    {"Tableau", "Power BI", "Looker"},
    {"Airflow", "dbt"},
    {"Django", "Flask", "FastAPI"},
    {"PyTorch", "TensorFlow"},
    {"Snowflake", "BigQuery", "Redshift", "Databricks"},
    {"Java", "Kotlin", "Scala", "C#"},
    {"Go", "Rust", "C++"},
    {"Node.js", "Django", "Spring Boot", ".NET"},
    {"Prometheus", "Grafana", "Datadog"},
    {"REST APIs", "GraphQL", "gRPC"},
]

# Left-hand boundary excludes '.', so ".NET" doesn't also fire inside "ASP.NET"
# twice; right-hand boundary allows '.', so "Python." at a sentence end matches.
_LEFT = r"(?<![A-Za-z0-9+#.])"
_RIGHT = r"(?![A-Za-z0-9+#])"


def _alias_regex(alias) -> re.Pattern:
    if isinstance(alias, Exact):
        return re.compile(_LEFT + alias.pattern + _RIGHT)
    escaped = re.escape(alias).replace(r"\ ", r"[\s\-]+")
    return re.compile(_LEFT + escaped + _RIGHT, re.IGNORECASE)


@lru_cache(maxsize=None)
def _compiled() -> dict[str, list[re.Pattern]]:
    out = {}
    for name, (_, aliases) in SKILLS.items():
        patterns = [_alias_regex(a) for a in aliases]
        # 'R', 'Go' etc. are only safe through their Exact alias
        if not any(isinstance(a, Exact) for a in aliases):
            patterns.insert(0, _alias_regex(name))
        out[name] = patterns
    return out


def category_of(skill: str) -> str:
    return SKILLS.get(skill, ("Custom", []))[0]


def find_skill(skill: str, text: str) -> re.Match | None:
    """First place `skill` (or any of its aliases) shows up in `text`."""
    patterns = _compiled().get(skill) or [_alias_regex(skill)]
    best = None
    for pattern in patterns:
        m = pattern.search(text)
        if m and (best is None or m.start() < best.start()):
            best = m
    return best


def extract_skills(text: str, extra: list[str] | None = None) -> set[str]:
    found = {name for name in SKILLS if find_skill(name, text)}
    for custom in extra or []:
        if custom and find_skill(custom, text):
            found.add(custom)
    return found


def implied_by(skills: set[str]) -> dict[str, str]:
    """{implied skill: the skill that implies it}, following chains one level deep."""
    implied: dict[str, str] = {}
    frontier = list(skills)
    while frontier:
        src = frontier.pop()
        for target in IMPLIES.get(src, []):
            if target not in skills and target not in implied:
                implied[target] = src
                frontier.append(target)
    return implied


def adjacent_to(skill: str, have: set[str]) -> list[str]:
    hits = set()
    for group in ADJACENT_GROUPS:
        if skill in group:
            hits |= (group & have) - {skill}
    return sorted(hits)


def normalise_custom(raw: str) -> list[str]:
    """Parse the sidebar 'extra skills' box: comma or newline separated."""
    parts = re.split(r"[,\n;]", raw or "")
    seen, out = set(), []
    for p in parts:
        p = p.strip()
        if not p or len(p) > 40:
            continue
        # map onto a known canonical name if the recruiter typed an alias
        canonical = next((name for name in SKILLS if find_skill(name, p) and len(p) <= len(name) + 12), p)
        if canonical.lower() not in seen:
            seen.add(canonical.lower())
            out.append(canonical)
    return out
