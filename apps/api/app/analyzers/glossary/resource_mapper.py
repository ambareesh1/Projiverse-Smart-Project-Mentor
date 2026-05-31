"""Map glossary terms to reliable documentation URLs."""

from __future__ import annotations

INTERNAL_LEARN_PATHS = {
    "frontend": "/learn/frontend",
    "backend": "/learn/backend",
    "api": "/learn/api",
    "database": "/learn/database",
    "security": "/learn/system-design",
    "devops": "/learn/system-design",
    "ai": "/learn/system-design",
    "general": "/learn/system-design",
}

EXTERNAL_DOC_URLS: dict[str, str] = {
    "react": "https://react.dev/learn",
    "next.js": "https://nextjs.org/docs",
    "nextjs": "https://nextjs.org/docs",
    "vue": "https://vuejs.org/guide/introduction.html",
    "angular": "https://angular.dev/overview",
    "javascript": "https://developer.mozilla.org/en-US/docs/Web/JavaScript",
    "typescript": "https://www.typescriptlang.org/docs/",
    "html": "https://developer.mozilla.org/en-US/docs/Web/HTML",
    "css": "https://developer.mozilla.org/en-US/docs/Web/CSS",
    "fastapi": "https://fastapi.tiangolo.com/",
    "django": "https://docs.djangoproject.com/en/stable/",
    "flask": "https://flask.palletsprojects.com/",
    "express": "https://expressjs.com/",
    "node.js": "https://nodejs.org/en/docs",
    "nodejs": "https://nodejs.org/en/docs",
    ".net": "https://learn.microsoft.com/en-us/dotnet/",
    "asp.net": "https://learn.microsoft.com/en-us/aspnet/core/",
    "csharp": "https://learn.microsoft.com/en-us/dotnet/csharp/",
    "java": "https://docs.oracle.com/en/java/",
    "spring": "https://spring.io/projects/spring-boot",
    "postgresql": "https://www.postgresql.org/docs/",
    "postgres": "https://www.postgresql.org/docs/",
    "mongodb": "https://www.mongodb.com/docs/",
    "mysql": "https://dev.mysql.com/doc/",
    "sqlite": "https://www.sqlite.org/docs.html",
    "docker": "https://docs.docker.com/",
    "kubernetes": "https://kubernetes.io/docs/home/",
    "jwt": "https://owasp.org/www-community/vulnerabilities/JSON_Web_Token_(JWT)_Cheat_Sheet_for_Java",
    "authentication": "https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/04-Authentication_Testing/README",
    "sqlalchemy": "https://docs.sqlalchemy.org/",
    "redis": "https://redis.io/docs/latest/",
}


def map_resource_url(term: str, *, category: str, framework_hint: str = "") -> str:
    """Resolve the best documentation URL for a glossary term."""
    candidates = (
        term.lower(),
        framework_hint.lower(),
        category.lower(),
    )
    for key in candidates:
        if key and key in EXTERNAL_DOC_URLS:
            return EXTERNAL_DOC_URLS[key]

    lowered_term = term.lower()
    for key, url in EXTERNAL_DOC_URLS.items():
        if key in lowered_term or lowered_term in key:
            return url

    return INTERNAL_LEARN_PATHS.get(category, INTERNAL_LEARN_PATHS["general"])
