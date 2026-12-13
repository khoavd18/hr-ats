"""Versioned contracts for synthetic fixtures; independent of production CV schemas."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

Level = Literal["high", "medium", "low", "insufficient"]
Career = Literal["backend", "frontend", "accounting", "sales", "marketing", "hr"]
Layout = Literal["one_column", "two_column", "table", "avatar", "english", "scan"]
Month = Annotated[str, Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]
Text = Annotated[str, Field(min_length=1)]


class FixtureModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Experience(FixtureModel):
    company: Text
    title: Text
    start: Month
    end: Month
    description: Text


class Education(FixtureModel):
    school: Text
    degree: Text
    major: Text
    start: Month
    end: Month


class CVLabel(FixtureModel):
    schema_version: Literal[1] = 1
    synthetic: Literal[True] = True
    id: Annotated[str, Field(pattern=r"^cv_\d{4,5}$")]
    file_name: Annotated[str, Field(pattern=r"^cv_\d{4,5}\.(pdf|docx)$")]
    layout: Layout
    language: Literal["vi", "en"]
    career: Career
    region: Literal["north", "central", "south"]
    gender: Literal["Nam", "Nữ"]
    full_name: Text
    email: Annotated[str, Field(pattern=r"^cv_\d{4,5}@example\.com$")]
    phone: Annotated[str, Field(pattern=r"^09\d{2} 000 \d{3}$")]
    date_of_birth: Annotated[str, Field(pattern=r"^\d{4}-\d{2}-\d{2}$")]
    location: Text
    current_title: Text
    years_experience: Annotated[int, Field(ge=0)]
    skills: Annotated[list[Text], Field(min_length=1)]
    experience: Annotated[list[Experience], Field(min_length=1)]
    education: Annotated[list[Education], Field(min_length=1)]
    expected_level: Annotated[dict[str, Level], Field(min_length=5, max_length=5)]

    @model_validator(mode="after")
    def matching_file_id(self) -> "CVLabel":
        if self.file_name.rsplit(".", 1)[0] != self.id:
            raise ValueError("CV filename must match its label ID")
        return self


class Job(FixtureModel):
    id: Text
    title: Text
    description: Text
    must_have: Annotated[list[Text], Field(min_length=1)]
    nice_to_have: Annotated[list[Text], Field(min_length=1)]


class JobDataset(FixtureModel):
    schema_version: Literal[1] = 1
    synthetic: Literal[True] = True
    seed: int
    reference_date: Literal["2026-01-01"] = "2026-01-01"
    jobs: Annotated[list[Job], Field(min_length=5, max_length=5)]
    expected_level: Annotated[dict[str, dict[str, Level]], Field(min_length=1)]

    @model_validator(mode="after")
    def complete_job_matrix(self) -> "JobDataset":
        job_ids = {job.id for job in self.jobs}
        if len(job_ids) != 5 or any(set(row) != job_ids for row in self.expected_level.values()):
            raise ValueError("Expected levels must cover each unique Job")
        return self


class GoldenFeedbackSummary(FixtureModel):
    """Aggregate HR feedback metadata without free-text comments or user identities."""

    total_votes: Annotated[int, Field(ge=1)]
    agree_count: Annotated[int, Field(ge=0)]
    disagree_count: Annotated[int, Field(ge=0)]
    stage: Annotated[str, Field(min_length=1, max_length=32)]
    rejected_reason_code: Annotated[str, Field(min_length=1, max_length=32)] | None = None

    @model_validator(mode="after")
    def consistent_votes(self) -> "GoldenFeedbackSummary":
        if self.agree_count + self.disagree_count != self.total_votes:
            raise ValueError("agree_count + disagree_count must equal total_votes")
        return self


class GoldenEvalCase(FixtureModel):
    """Anonymized, consent-backed HR feedback case for offline scoring evaluation.

    Never stores candidate names, contact details, raw CV files, free-text HR comments,
    or raw database UUIDs.
    """

    schema_version: Literal[1] = 1
    case_id: Annotated[str, Field(pattern=r"^case_[0-9a-f]{12}$")]
    split: Literal["eval", "holdout"]
    job_ref: Annotated[str, Field(pattern=r"^job_[0-9a-f]{12}$")]
    job_title: Text
    job_description: Text
    must_have: Annotated[list[Text], Field(min_length=1)]
    nice_to_have: list[Text] = Field(default_factory=list)
    anonymized_cv_text: Text
    expected_level: Level
    feedback: GoldenFeedbackSummary
    baseline_ai_level: Level | None = None
    baseline_ai_score: Annotated[int, Field(ge=0, le=100)] | None = None
    baseline_ai_model: Annotated[str, Field(max_length=200)] | None = None
    baseline_ai_prompt_version: Annotated[str, Field(max_length=100)] | None = None
