"""Three independent parse calls, with the bounded retries owned by the adapter."""

from concurrent.futures import Future, ThreadPoolExecutor
from contextvars import copy_context
from dataclasses import dataclass, field

from pydantic import BaseModel

from hr_ats_ai.anonymize import local_identity, prepare_cv_for_ai
from hr_ats_ai.llm import LLMClient, get_llm_client
from hr_ats_ai.prompts import load_prompt
from hr_ats_ai.schemas import ParseBasic, ParsedCV, ParseExperience, ParseSkills


@dataclass(frozen=True)
class ParseResult:
    parsed: ParsedCV = field(repr=False)
    model: str
    prompt_version: str


def parse_cv(text: str, *, client: LLMClient | None = None, version: int = 1) -> ParseResult:
    """Keep explicit identity local and sanitize before every provider call."""
    full_name, location = local_identity(text)
    text = prepare_cv_for_ai(text, full_name)
    client = client if client is not None else get_llm_client()
    parts: tuple[tuple[str, type[BaseModel]], ...] = (
        ("parse_cv_basic", ParseBasic),
        ("parse_cv_experience", ParseExperience),
        ("parse_cv_skills", ParseSkills),
    )
    prompts = [load_prompt(task, version).render(text=text) for task, _ in parts]
    with ThreadPoolExecutor(max_workers=3, thread_name_prefix="cv-parse") as pool:
        futures: list[Future[BaseModel]] = [
            pool.submit(
                copy_context().run,
                client.complete_json,
                system=prompt.system,
                user=prompt.user,
                schema=schema,
                temperature=0,
            )
            for prompt, (_, schema) in zip(prompts, parts, strict=True)
        ]
        merged = {}
        for future in futures:
            merged.update(future.result().model_dump())
    # Providers receive masked identities; their guesses must not replace local values.
    merged.update(full_name=full_name, location=location)
    return ParseResult(ParsedCV.model_validate(merged), client.model, prompts[0].prompt_version)
