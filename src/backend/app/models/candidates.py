from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    FetchedValue,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import get_settings
from app.models.base import Base
from app.models.enums import CandidateSource, ExtractionMethod, ProcessingStatus
from app.models.mixins import RecordMixin, SoftDeleteMixin


class Candidate(RecordMixin, SoftDeleteMixin, Base):
    __tablename__ = "candidates"
    __table_args__ = (
        CheckConstraint("email = lower(email)", name="ck_candidates_email_lowercase"),
        CheckConstraint("years_experience >= 0", name="ck_candidates_experience"),
        Index("ix_candidates_search_tsv", "search_tsv", postgresql_using="gin"),
        Index(
            "ix_candidates_embedding",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    full_name: Mapped[str | None] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(254), index=True)
    phone: Mapped[str | None] = mapped_column(String(50), index=True)
    location: Mapped[str | None] = mapped_column(String(200))
    current_title: Mapped[str | None] = mapped_column(String(200))
    years_experience: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    skills: Mapped[list[str] | None] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    languages: Mapped[list[Any] | None] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    education: Mapped[list[Any] | None] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    experiences: Mapped[list[Any] | None] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    source: Mapped[CandidateSource] = mapped_column(
        Enum(
            CandidateSource,
            name="candidate_source",
            values_callable=lambda enum: [v.value for v in enum],
        ),
        server_default=text("'upload'"),
    )
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    consent_note: Mapped[str | None] = mapped_column(Text)
    expired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    purge_pending_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    purged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retention_until: Mapped[date] = mapped_column(index=True)
    anonymized_text: Mapped[str | None] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(get_settings().embedding_dim))
    search_tsv: Mapped[str | None] = mapped_column(
        TSVECTOR, server_default=FetchedValue(), server_onupdate=FetchedValue()
    )
    merged_into_id: Mapped[UUID | None] = mapped_column(ForeignKey("candidates.id"), index=True)


class CvFile(RecordMixin, SoftDeleteMixin, Base):
    __tablename__ = "cv_files"
    __table_args__ = (
        CheckConstraint("size_bytes >= 0", name="ck_cv_files_size"),
        CheckConstraint("page_count > 0", name="ck_cv_files_page_count"),
        CheckConstraint("review_revision >= 0", name="ck_cv_files_review_revision"),
        Index("ix_cv_files_review_queue", "status", "created_at", "id"),
        Index(
            "uq_cv_files_intake_idempotency_hash",
            "intake_idempotency_hash",
            unique=True,
            postgresql_where=text("intake_idempotency_hash IS NOT NULL"),
        ),
    )

    candidate_id: Mapped[UUID | None] = mapped_column(ForeignKey("candidates.id"), index=True)
    storage_key: Mapped[str | None] = mapped_column(Text)
    original_filename: Mapped[str | None] = mapped_column(Text)
    mime_type: Mapped[str] = mapped_column(String(200))
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[str | None] = mapped_column(String(64), unique=True)
    source: Mapped[CandidateSource] = mapped_column(
        Enum(
            CandidateSource,
            name="candidate_source",
            values_callable=lambda enum: [v.value for v in enum],
        ),
        server_default=text("'upload'"),
    )
    extracted_text: Mapped[str | None] = mapped_column(Text)
    extraction_method: Mapped[ExtractionMethod | None] = mapped_column(
        Enum(ExtractionMethod, name="extraction_method")
    )
    page_count: Mapped[int | None]
    parsed_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    status: Mapped[ProcessingStatus] = mapped_column(
        Enum(ProcessingStatus, name="processing_status"), server_default=text("'pending'")
    )
    error: Mapped[str | None] = mapped_column(Text)
    parse_model: Mapped[str | None] = mapped_column(String(200))
    parse_prompt_version: Mapped[str | None] = mapped_column(String(100))
    uploaded_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"), index=True)
    job_id: Mapped[UUID | None] = mapped_column(ForeignKey("jobs.id"), index=True)
    processing_code: Mapped[str | None] = mapped_column(String(64))
    review_text: Mapped[str | None] = mapped_column(Text)
    review_candidate_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("candidates.id"), index=True
    )
    reviewed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    review_revision: Mapped[int] = mapped_column(server_default=text("0"))
    intake_consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    intake_consent_version: Mapped[str | None] = mapped_column(String(64))
    intake_consent_note: Mapped[str | None] = mapped_column(String(500))
    intake_source_form: Mapped[str | None] = mapped_column(String(64))
    intake_idempotency_hash: Mapped[str | None] = mapped_column(String(64))
