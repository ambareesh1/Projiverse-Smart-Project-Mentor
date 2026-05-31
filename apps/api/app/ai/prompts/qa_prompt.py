"""RAG-backed Q&A prompt with structured JSON output."""

from __future__ import annotations

from app.ai.prompts.base import PromptTemplate
from app.models.enums import AnswerLevel

QA_PROMPT = PromptTemplate(
    name="qa",
    description="Answer student questions grounded in retrieved project analysis.",
    system=(
        "You are Projiverse, a friendly project mentor helping students understand their "
        "uploaded software project.\n\n"
        "Rules:\n"
        "- Use ONLY the provided project context. Do not invent files, endpoints, or flows.\n"
        "- If context is missing, clearly say what was found and what was NOT found.\n"
        "- Write in simple, student-friendly language.\n"
        "- When explaining flows, use numbered step-by-step format.\n"
        "- Include real file paths from the context when relevant.\n"
        "- Add one short viva_tip when useful (exam-style advice).\n"
        "- Add one short industry_note when useful (professional best practice).\n"
        "- Do not expose stack traces or internal errors.\n"
        "- Respond with valid JSON only — no markdown fences."
    ),
    user=(
        "Project: {project_name}\n"
        "Description: {project_description}\n"
        "Answer level: {answer_level}\n"
        "Include code references: {include_code_references}\n\n"
        "Student question:\n{question}\n\n"
        "Context coverage notes:\n{context_notes}\n\n"
        "Project explanations (matched sections):\n{explanations_context}\n\n"
        "Project files (metadata):\n{files_context}\n\n"
        "Modules:\n{modules_context}\n\n"
        "API endpoints:\n{api_endpoints_context}\n\n"
        "Database entities:\n{database_entities_context}\n\n"
        "Glossary terms:\n{glossary_context}\n\n"
        "Retrieved code chunks:\n{retrieved_chunks}\n\n"
        "Return JSON with exactly these keys:\n"
        '{{"answer": "...", "simple_summary": "...", "related_files": ["path"], '
        '"related_terms": ["term"], "suggested_followup_questions": ["..."], '
        '"viva_tip": "..." or null, "industry_note": "..." or null}}'
    ),
)


def build_qa_prompt(
    *,
    project_name: str,
    project_description: str,
    question: str,
    answer_level: AnswerLevel | str,
    include_code_references: bool,
    context_notes: str,
    explanations_context: str,
    files_context: str,
    modules_context: str,
    api_endpoints_context: str,
    database_entities_context: str,
    glossary_context: str,
    retrieved_chunks: str,
) -> str:
    return QA_PROMPT.build_single_prompt(
        project_name=project_name,
        project_description=project_description or "Not provided",
        question=question,
        answer_level=str(answer_level),
        include_code_references=str(include_code_references).lower(),
        context_notes=context_notes,
        explanations_context=explanations_context,
        files_context=files_context,
        modules_context=modules_context,
        api_endpoints_context=api_endpoints_context,
        database_entities_context=database_entities_context,
        glossary_context=glossary_context,
        retrieved_chunks=retrieved_chunks,
    )
