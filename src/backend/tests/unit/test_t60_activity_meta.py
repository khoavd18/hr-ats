"""T60: Unit tests for strict allowlisted ActivityMeta extraction (zero note/PII leak)."""

from app.models.enums import ActivityType, AiLevel, ApplicationStage
from app.services.activity import extract_activity_meta


def test_extract_activity_meta_stage_changed_and_undo():
    meta = extract_activity_meta(
        ActivityType.stage_changed,
        {
            "from_stage": "screening",
            "to_stage": "submitted",
            "undo_of": "11111111-1111-4111-8111-111111111111",
            "extra_secret": "do-not-expose",
        },
    )
    assert meta.from_stage == ApplicationStage.screening
    assert meta.to_stage == ApplicationStage.submitted
    assert meta.is_undo is True
    assert "extra_secret" not in meta.model_dump()


def test_extract_activity_meta_never_leaks_note_free_text():
    meta = extract_activity_meta(
        ActivityType.note,
        {"text": "Nội dung ghi chú nhạy cảm 0900123456 secret@example.invalid"},
    )
    dumped = str(meta.model_dump())
    assert "nhạy cảm" not in dumped
    assert "0900123456" not in dumped
    assert "secret@example.invalid" not in dumped
    assert meta.is_merge is False

    merge_meta = extract_activity_meta(
        ActivityType.note,
        {"action": "candidate_merged", "source_id": "a", "target_id": "b"},
    )
    assert merge_meta.is_merge is True


def test_extract_activity_meta_ai_feedback_and_invalid_values():
    fb = extract_activity_meta(
        ActivityType.ai_feedback,
        {"verdict": "disagree", "corrected_level": "high", "comment": "Bình luận riêng"},
    )
    assert fb.verdict == "disagree"
    assert fb.corrected_level == AiLevel.high
    assert "Bình luận riêng" not in str(fb.model_dump())

    invalid = extract_activity_meta(
        ActivityType.stage_changed,
        {"from_stage": "bogus", "to_stage": 123},
    )
    assert invalid.from_stage is None
    assert invalid.to_stage is None
