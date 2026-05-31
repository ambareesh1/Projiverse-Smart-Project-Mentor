"""Prompt template registry."""

from __future__ import annotations

from app.ai.prompts.architecture_prompt import ARCHITECTURE_PROMPT, build_architecture_prompt
from app.ai.prompts.base import PromptTemplate
from app.ai.prompts.basics_prompt import BASICS_PROMPT, build_basics_prompt
from app.ai.prompts.diagrams_prompt import DIAGRAMS_PROMPT, build_diagrams_prompt
from app.ai.prompts.glossary_prompt import GLOSSARY_PROMPT, build_glossary_prompt
from app.ai.prompts.overview_prompt import OVERVIEW_PROMPT, build_overview_prompt
from app.ai.prompts.qa_prompt import QA_PROMPT, build_qa_prompt
from app.ai.prompts.viva_prompt import VIVA_PROMPT, build_viva_prompt

PROMPT_REGISTRY: dict[str, PromptTemplate] = {
    OVERVIEW_PROMPT.name: OVERVIEW_PROMPT,
    BASICS_PROMPT.name: BASICS_PROMPT,
    ARCHITECTURE_PROMPT.name: ARCHITECTURE_PROMPT,
    GLOSSARY_PROMPT.name: GLOSSARY_PROMPT,
    DIAGRAMS_PROMPT.name: DIAGRAMS_PROMPT,
    VIVA_PROMPT.name: VIVA_PROMPT,
    QA_PROMPT.name: QA_PROMPT,
}

__all__ = [
    "PROMPT_REGISTRY",
    "ARCHITECTURE_PROMPT",
    "BASICS_PROMPT",
    "DIAGRAMS_PROMPT",
    "GLOSSARY_PROMPT",
    "OVERVIEW_PROMPT",
    "QA_PROMPT",
    "VIVA_PROMPT",
    "PromptTemplate",
    "build_architecture_prompt",
    "build_basics_prompt",
    "build_diagrams_prompt",
    "build_glossary_prompt",
    "build_overview_prompt",
    "build_qa_prompt",
    "build_viva_prompt",
]
