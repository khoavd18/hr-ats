"""T57: Offline unit tests for bulk email schema guards and template validation."""

from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.errors import AppError
from app.email.render import validate_template
from app.schemas.email import MAX_BULK_EMAIL, BulkEmailPreviewInput, BulkEmailSendInput


def test_bulk_email_preview_input_dedupes_bounds_and_checks_single_line_subject():
    a, b = uuid4(), uuid4()
    tpl = uuid4()
    parsed = BulkEmailPreviewInput(application_ids=[a, b, a], template_id=tpl)
    assert parsed.application_ids == [a, b]

    with pytest.raises(ValidationError):
        BulkEmailPreviewInput(application_ids=[], template_id=tpl)

    with pytest.raises(ValidationError):
        BulkEmailPreviewInput(
            application_ids=[uuid4() for _ in range(MAX_BULK_EMAIL + 1)],
            template_id=tpl,
        )

    with pytest.raises(ValidationError):
        BulkEmailPreviewInput(
            application_ids=[a],
            template_id=tpl,
            subject="Tiêu đề\nchèn header",
        )


def test_bulk_email_send_input_requires_explicit_confirmed_true():
    app_id, tpl = uuid4(), uuid4()
    with pytest.raises(ValidationError):
        BulkEmailSendInput(application_ids=[app_id], template_id=tpl)  # type: ignore[call-arg]

    with pytest.raises(ValidationError):
        BulkEmailSendInput(
            application_ids=[app_id],
            template_id=tpl,
            confirmed=False,  # type: ignore[arg-type]
        )

    valid = BulkEmailSendInput(application_ids=[app_id], template_id=tpl, confirmed=True)
    assert valid.confirmed is True


def test_bulk_email_custom_template_validation_blocks_unsafe_syntax():
    assert validate_template("Chào {{candidate_name}}, cảm ơn ứng tuyển {{job_title}}.") == {
        "candidate_name",
        "job_title",
    }
    with pytest.raises(AppError) as exc_info:
        validate_template("{% if true %}hack{% endif %}")
    assert exc_info.value.code == "EMAIL_TEMPLATE_INVALID"

    with pytest.raises(AppError) as unknown_info:
        validate_template("Xin chào {{secret_field}}")
    assert unknown_info.value.code == "EMAIL_VARIABLE_UNKNOWN"
