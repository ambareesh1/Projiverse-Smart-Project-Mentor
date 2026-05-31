"""Evidence-based tech stack detection from manifest files and project paths."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from app.analyzers.manifest_parsers import (
    basename,
    file_contains_any,
    index_files_by_basename,
    is_manifest_file,
    normalize_path,
    parse_package_json,
    parse_pyproject_toml,
    parse_requirements_txt,
)
from app.analyzers.nl_summary import build_natural_language_summary
from app.core.logging import get_logger
from app.schemas.tech_stack import (
    AiMlStackSchema,
    AuthStackSchema,
    BackendStackSchema,
    DatabaseStackSchema,
    DevOpsStackSchema,
    FrontendStackSchema,
    TechStackSummarySchema,
)

logger = get_logger(__name__)


@dataclass
class ProjectFileRef:
    path: str
    file_name: str
    language: str | None = None


@dataclass
class DetectionInput:
    project_id: str
    files: list[ProjectFileRef] = field(default_factory=list)
    file_contents: dict[str, str] = field(default_factory=dict)
    extraction_root: Path | None = None


class TechStackDetectorService:
    """Detects frontend, backend, database, AI/ML, DevOps, and auth from project evidence."""

    def detect(self, detection_input: DetectionInput) -> TechStackSummarySchema:
        paths = [normalize_path(f.path) for f in detection_input.files]
        path_index = index_files_by_basename(paths)
        contents = self._resolve_contents(detection_input, paths)

        frontend = self._detect_frontend(path_index, contents, paths)
        backend = self._detect_backend(path_index, contents, paths)
        database = self._detect_database(path_index, contents, paths)
        ai_ml = self._detect_ai_ml(path_index, contents)
        devops = self._detect_devops(path_index, contents, paths)
        auth = self._detect_auth(path_index, contents)
        package_managers = self._detect_package_managers(path_index, contents)

        summary = TechStackSummarySchema(
            frontend=frontend,
            backend=backend,
            database=database,
            ai_ml=ai_ml,
            devops=devops,
            auth=auth,
            package_managers=package_managers,
            confidence_score=self._confidence_score(
                frontend, backend, database, ai_ml, devops, auth, package_managers,
            ),
        )
        summary.natural_language_summary = build_natural_language_summary(summary)

        logger.info(
            "tech_stack_detected",
            project_id=detection_input.project_id,
            confidence=summary.confidence_score,
        )
        return summary

    def _resolve_contents(
        self,
        detection_input: DetectionInput,
        paths: list[str],
    ) -> dict[str, str]:
        contents = dict(detection_input.file_contents)
        root = detection_input.extraction_root
        if root is None or not root.is_dir():
            return contents

        for path in paths:
            if not is_manifest_file(path):
                continue
            key = normalize_path(path)
            if key in contents:
                continue
            file_path = root / Path(*key.split("/"))
            if not file_path.is_file():
                continue
            try:
                text = file_path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if text:
                contents[key] = text
                contents[basename(path)] = text
        return contents

    def _detect_frontend(
        self,
        path_index: dict[str, list[str]],
        contents: dict[str, str],
        paths: list[str],
    ) -> FrontendStackSchema:
        evidence: list[str] = []
        framework = "Unknown"
        language = "Unknown"

        pkg_paths = path_index.get("package.json", [])
        for pkg_path in pkg_paths:
            content = contents.get(pkg_path) or contents.get("package.json")
            if not content:
                continue
            parsed = parse_package_json(content)
            deps = parsed["dependencies"]
            if "next" in deps:
                framework = "Next.js"
                evidence.append(f"package.json dependency 'next' in {pkg_path}")
            elif "react" in deps or "react-dom" in deps:
                framework = "React"
                evidence.append(f"package.json dependency 'react' in {pkg_path}")
            elif "@angular/core" in deps:
                framework = "Angular"
                evidence.append(f"package.json dependency '@angular/core' in {pkg_path}")
            elif "vue" in deps:
                framework = "Vue"
                evidence.append(f"package.json dependency 'vue' in {pkg_path}")
            if "typescript" in deps:
                language = "TypeScript"
                evidence.append(f"package.json dependency 'typescript' in {pkg_path}")
            elif framework != "Unknown" and language == "Unknown":
                language = "JavaScript"
                evidence.append(f"JavaScript inferred from frontend framework in {pkg_path}")

        if any(path.endswith(("tsconfig.json", "jsconfig.json")) for path in paths):
            if language == "Unknown":
                language = "TypeScript"
            evidence.append("tsconfig.json present")

        if any("next.config" in path for path in paths) and framework == "Unknown":
            framework = "Next.js"
            evidence.append("next.config file present")

        if framework == "Unknown" and not evidence:
            framework = "None"

        return FrontendStackSchema(framework=framework, language=language, evidence=evidence)

    def _detect_backend(
        self,
        path_index: dict[str, list[str]],
        contents: dict[str, str],
        paths: list[str],
    ) -> BackendStackSchema:
        evidence: list[str] = []
        framework = "Unknown"
        language = "Unknown"

        for req_path in path_index.get("requirements.txt", []):
            content = contents.get(req_path) or contents.get("requirements.txt", "")
            packages = parse_requirements_txt(content)
            if "fastapi" in packages:
                framework, language = "FastAPI", "Python"
                evidence.append(f"requirements.txt lists fastapi in {req_path}")
            elif "django" in packages:
                framework, language = "Django", "Python"
                evidence.append(f"requirements.txt lists django in {req_path}")
            elif "flask" in packages:
                framework, language = "Flask", "Python"
                evidence.append(f"requirements.txt lists flask in {req_path}")

        for toml_path in path_index.get("pyproject.toml", []):
            content = contents.get(toml_path) or contents.get("pyproject.toml", "")
            packages = parse_pyproject_toml(content)
            if "fastapi" in packages and framework == "Unknown":
                framework, language = "FastAPI", "Python"
                evidence.append(f"pyproject.toml lists fastapi in {toml_path}")

        for pkg_path in path_index.get("package.json", []):
            content = contents.get(pkg_path) or contents.get("package.json", "")
            parsed = parse_package_json(content)
            deps = parsed["dependencies"]
            if "express" in deps:
                framework, language = "Express", "Node"
                evidence.append(f"package.json dependency 'express' in {pkg_path}")
            elif "@nestjs/core" in deps:
                framework, language = "NestJS", "Node"
                evidence.append(f"package.json dependency '@nestjs/core' in {pkg_path}")

        for path in paths:
            lower = path.lower()
            if lower.endswith(".csproj") or "program.cs" in lower or "startup.cs" in lower:
                framework, language = ".NET", "C#"
                evidence.append(f".NET project file detected: {path}")
                break

        for pom_path in path_index.get("pom.xml", []):
            content = contents.get(pom_path) or contents.get("pom.xml", "")
            if "spring-boot" in content.lower():
                framework, language = "Spring Boot", "Java"
                evidence.append(f"pom.xml references spring-boot in {pom_path}")

        gradle_paths = path_index.get("build.gradle", []) + path_index.get(
            "build.gradle.kts",
            [],
        )
        for gradle_path in gradle_paths:
            content = contents.get(gradle_path) or contents.get("build.gradle", "")
            if "org.springframework.boot" in content:
                framework, language = "Spring Boot", "Java"
                evidence.append(f"build.gradle references Spring Boot in {gradle_path}")

        if framework == "Unknown" and not evidence:
            framework = "None"

        return BackendStackSchema(framework=framework, language=language, evidence=evidence)

    def _detect_database(
        self,
        path_index: dict[str, list[str]],
        contents: dict[str, str],
        paths: list[str],
    ) -> DatabaseStackSchema:
        evidence: list[str] = []
        db_type = "Unknown"

        def set_db(candidate: str, reason: str) -> None:
            nonlocal db_type
            if db_type == "Unknown":
                db_type = candidate
            evidence.append(reason)

        for env_path in path_index.get(".env.example", []):
            content = (contents.get(env_path) or contents.get(".env.example", "")).lower()
            for needle, label in (
                ("postgresql", "PostgreSQL"),
                ("postgres", "PostgreSQL"),
                ("mysql", "MySQL"),
                ("mongodb", "MongoDB"),
                ("sql server", "SQL Server"),
                ("sqlite", "SQLite"),
            ):
                if needle in content:
                    set_db(label, f".env.example mentions {needle} in {env_path}")

        for req_path in path_index.get("requirements.txt", []):
            content = contents.get(req_path) or contents.get("requirements.txt", "")
            hits = file_contains_any(
                content,
                ["psycopg", "asyncpg", "django-postgres", "pymongo", "mysqlclient", "sqlite"],
            )
            mapping = {
                "psycopg": "PostgreSQL",
                "asyncpg": "PostgreSQL",
                "django-postgres": "PostgreSQL",
                "pymongo": "MongoDB",
                "mysqlclient": "MySQL",
                "sqlite": "SQLite",
            }
            for hit in hits:
                set_db(mapping.get(hit, "Unknown"), f"requirements.txt lists {hit} in {req_path}")

        prisma_paths = path_index.get("schema.prisma", []) + path_index.get(
            "prisma.schema",
            [],
        )
        for prisma_path in prisma_paths:
            content = (contents.get(prisma_path) or "").lower()
            if 'provider = "postgresql"' in content:
                set_db("PostgreSQL", f"Prisma provider postgresql in {prisma_path}")
            elif 'provider = "mysql"' in content:
                set_db("MySQL", f"Prisma provider mysql in {prisma_path}")
            elif 'provider = "mongodb"' in content:
                set_db("MongoDB", f"Prisma provider mongodb in {prisma_path}")
            elif 'provider = "sqlite"' in content:
                set_db("SQLite", f"Prisma provider sqlite in {prisma_path}")

        for path in paths:
            if path.lower().endswith(".sql"):
                content = contents.get(path, "").lower()
                if "create table" in content:
                    set_db(db_type if db_type != "Unknown" else "SQL", f"SQL schema in {path}")

        for compose_path in path_index.get("docker-compose.yml", []) + path_index.get(
            "docker-compose.yaml",
            [],
        ):
            content = (contents.get(compose_path) or "").lower()
            if "postgres" in content:
                set_db("PostgreSQL", f"docker-compose postgres service in {compose_path}")
            elif "mysql" in content:
                set_db("MySQL", f"docker-compose mysql service in {compose_path}")
            elif "mongo" in content:
                set_db("MongoDB", f"docker-compose mongo service in {compose_path}")

        return DatabaseStackSchema(type=db_type, evidence=evidence)

    def _detect_ai_ml(
        self,
        path_index: dict[str, list[str]],
        contents: dict[str, str],
    ) -> AiMlStackSchema:
        evidence: list[str] = []
        libraries: list[str] = []

        ai_packages = {
            "opencv-python": "OpenCV",
            "opencv-python-headless": "OpenCV",
            "tensorflow": "TensorFlow",
            "torch": "PyTorch",
            "scikit-learn": "scikit-learn",
            "transformers": "Transformers",
            "langchain": "LangChain",
            "numpy": "NumPy",
            "pandas": "Pandas",
        }

        for req_path in path_index.get("requirements.txt", []):
            content = contents.get(req_path) or contents.get("requirements.txt", "")
            for pkg, label in ai_packages.items():
                if pkg in parse_requirements_txt(content) and label not in libraries:
                    libraries.append(label)
                    evidence.append(f"requirements.txt lists {pkg} in {req_path}")

        for toml_path in path_index.get("pyproject.toml", []):
            content = contents.get(toml_path) or contents.get("pyproject.toml", "")
            for pkg, label in ai_packages.items():
                if pkg in parse_pyproject_toml(content) and label not in libraries:
                    libraries.append(label)
                    evidence.append(f"pyproject.toml lists {pkg} in {toml_path}")

        for pkg_path in path_index.get("package.json", []):
            content = contents.get(pkg_path) or contents.get("package.json", "")
            parsed = parse_package_json(content)
            for dep in ("@tensorflow/tfjs", "brain.js"):
                if dep in parsed["dependencies"]:
                    libraries.append(dep)
                    evidence.append(f"package.json dependency '{dep}' in {pkg_path}")

        return AiMlStackSchema(detected=bool(libraries), libraries=libraries, evidence=evidence)

    def _detect_devops(
        self,
        path_index: dict[str, list[str]],
        contents: dict[str, str],
        paths: list[str],
    ) -> DevOpsStackSchema:
        evidence: list[str] = []
        docker = False
        kubernetes = False
        ci_cd: list[str] = []

        has_dockerfile = path_index.get("dockerfile") or any(
            path.lower().endswith("dockerfile") for path in paths
        )
        if has_dockerfile:
            docker = True
            evidence.append("Dockerfile present")

        if path_index.get("docker-compose.yml") or path_index.get("docker-compose.yaml"):
            docker = True
            evidence.append("docker-compose file present")

        for path in paths:
            lower = path.lower()
            if "/.github/workflows/" in lower:
                ci_cd.append("GitHub Actions")
                evidence.append(f"GitHub Actions workflow: {path}")
            if ".gitlab-ci.yml" in lower:
                ci_cd.append("GitLab CI")
                evidence.append(f"GitLab CI config: {path}")
            if "jenkinsfile" in lower:
                ci_cd.append("Jenkins")
                evidence.append(f"Jenkinsfile: {path}")
            if "/k8s/" in lower or "deployment.yaml" in lower or "kubernetes" in lower:
                kubernetes = True
                evidence.append(f"Kubernetes manifest: {path}")

        ci_cd = sorted(set(ci_cd))
        return DevOpsStackSchema(
            docker=docker,
            kubernetes=kubernetes,
            ci_cd=ci_cd,
            evidence=evidence,
        )

    def _detect_auth(
        self,
        path_index: dict[str, list[str]],
        contents: dict[str, str],
    ) -> AuthStackSchema:
        evidence: list[str] = []
        auth_type = "Unknown"
        detected = False

        def note(candidate: str, reason: str) -> None:
            nonlocal auth_type, detected
            detected = True
            if auth_type == "Unknown":
                auth_type = candidate
            evidence.append(reason)

        for req_path in path_index.get("requirements.txt", []):
            content = contents.get(req_path) or contents.get("requirements.txt", "")
            lowered = content.lower()
            if "python-jose" in lowered or "pyjwt" in lowered:
                note("JWT", f"requirements.txt JWT library in {req_path}")
            if "authlib" in lowered:
                note("OAuth", f"requirements.txt authlib in {req_path}")
            if "firebase-admin" in lowered:
                note("Firebase", f"requirements.txt firebase-admin in {req_path}")

        for pkg_path in path_index.get("package.json", []):
            content = contents.get(pkg_path) or contents.get("package.json", "")
            parsed = parse_package_json(content)
            deps = parsed["dependencies"]
            if "passport-jwt" in deps or "jsonwebtoken" in deps:
                note("JWT", f"package.json JWT dependency in {pkg_path}")
            if "passport-google-oauth20" in deps or "@auth0/nextjs-auth0" in deps:
                note("OAuth", f"package.json OAuth dependency in {pkg_path}")
            if "firebase-admin" in deps or "firebase" in deps:
                note("Firebase", f"package.json Firebase dependency in {pkg_path}")
            if "express-session" in deps or "cookie-session" in deps:
                note("Session", f"package.json session dependency in {pkg_path}")

        for env_path in path_index.get(".env.example", []):
            content = (contents.get(env_path) or "").lower()
            if "jwt" in content:
                note("JWT", f".env.example JWT variable in {env_path}")

        return AuthStackSchema(detected=detected, type=auth_type, evidence=evidence)

    def _detect_package_managers(
        self,
        path_index: dict[str, list[str]],
        contents: dict[str, str],
    ) -> list[str]:
        managers: list[str] = []
        if path_index.get("package-lock.json"):
            managers.append("npm")
        if path_index.get("yarn.lock"):
            managers.append("yarn")
        if path_index.get("pnpm-lock.yaml"):
            managers.append("pnpm")
        if path_index.get("requirements.txt") or path_index.get("pipfile"):
            managers.append("pip")
        if path_index.get("pyproject.toml"):
            content = contents.get("pyproject.toml", "")
            if "[tool.poetry" in content:
                managers.append("poetry")
            else:
                managers.append("pip")
        if path_index.get("pom.xml"):
            managers.append("maven")
        if path_index.get("build.gradle") or path_index.get("build.gradle.kts"):
            managers.append("gradle")
        return sorted(set(managers))

    def _confidence_score(
        self,
        frontend: FrontendStackSchema,
        backend: BackendStackSchema,
        database: DatabaseStackSchema,
        ai_ml: AiMlStackSchema,
        devops: DevOpsStackSchema,
        auth: AuthStackSchema,
        package_managers: list[str],
    ) -> float:
        evidence_count = sum(
            len(section.evidence)
            for section in (frontend, backend, database, ai_ml, devops, auth)
        )
        category_hits = 0
        if frontend.framework not in {"None", "Unknown"}:
            category_hits += 1
        if backend.framework not in {"None", "Unknown"}:
            category_hits += 1
        if database.type != "Unknown":
            category_hits += 1
        if ai_ml.detected:
            category_hits += 1
        if devops.docker or devops.kubernetes or devops.ci_cd:
            category_hits += 1
        if auth.detected:
            category_hits += 1
        if package_managers:
            category_hits += 1

        if evidence_count == 0:
            return 0.0

        raw = min(1.0, (category_hits / 7) * 0.6 + min(evidence_count, 10) / 10 * 0.4)
        return round(raw, 2)
