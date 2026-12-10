"""T49 unit tests for VN recruiting source classification and strengthened PII redaction."""

import pytest
from hr_ats_ai.anonymize import CVPrivacyError, anonymize, local_identity, prepare_cv_for_ai

from app.email.sources import clean_job_subject, detect_inbound_channel, is_noreply_sender


@pytest.mark.parametrize(
    ("sender", "expected"),
    [
        ("TopCV <notify@topcv.vn>", "topcv"),
        ("no-reply@mail.topcv.vn", "topcv"),
        ("apply@vietnamworks.com", "vietnamworks"),
        ("jobs@alerts.vietnamworks.com", "vietnamworks"),
        ("jobs-noreply@linkedin.com", "linkedin"),
        ("robot@itviec.com", "itviec"),
        ("apply@careerviet.vn", "careerviet"),
        ("apply@careerbuilder.vn", "careerviet"),
        ("talent@glints.com", "glints"),
        # Anti-spoofing and fallback cases
        ("attacker@not-topcv.vn", "direct_email"),
        ("attacker@topcv.vn.evil.invalid", "direct_email"),
        ("attacker@eviltopcv.vn", "direct_email"),
        ("candidate@example.invalid", "direct_email"),
        ("topcv.vn <candidate@example.invalid>", "direct_email"),
        ("", "direct_email"),
        ("malformed-address", "direct_email"),
    ],
)
def test_detect_inbound_channel_strict_domain_match(sender: str, expected: str) -> None:
    assert detect_inbound_channel(sender) == expected


@pytest.mark.parametrize(
    ("address", "expected"),
    [
        ("noreply@topcv.vn", True),
        ("no-reply@mail.vietnamworks.com", True),
        ("do_not_reply+123@example.invalid", True),
        ("jobs-noreply@linkedin.com", True),
        ("notifications@linkedin.com", True),
        ("mailer-daemon@example.invalid", True),
        ("candidate@example.invalid", False),
        ("noreply-alert@example.invalid", True),
        ("", False),
    ],
)
def test_is_noreply_sender(address: str, expected: bool) -> None:
    assert is_noreply_sender(address) is expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Fwd: [TopCV] Kỹ sư Python", "Kỹ sư Python"),
        ("RE: FW: [VietnamWorks] - Kế toán tổng hợp", "Kế toán tổng hợp"),
        ("Chuyển tiếp: [ITviec]: Backend Engineer", "Backend Engineer"),
        ("[CareerBuilder] Nhân viên kinh doanh", "Nhân viên kinh doanh"),
        ("[Glints] Product Designer", "Product Designer"),
        ("[JOB-1234ABCD] [TopCV] Kỹ sư Python", "[JOB-1234ABCD] [TopCV] Kỹ sư Python"),
        ("  Kỹ sư dữ liệu  ", "Kỹ sư dữ liệu"),
    ],
)
def test_clean_job_subject(raw: str, expected: str) -> None:
    assert clean_job_subject(raw) == expected


@pytest.mark.parametrize(
    "private_line",
    [
        "Quốc tịch: Việt Nam",
        "Quê quán: Tỉnh Giả",
        "Nguyên quán: Huyện Giả",
        "Hometown: Synthetic City",
        "Dân tộc: Kinh",
        "Tôn giáo: Không",
        "Chiều cao: 170cm",
        "Cân nặng: 60kg",
        "Người tham chiếu: Ông Giả - Giám đốc",
        "References: Synthetic Referee",
        "Tình trạng gia đình: Độc thân",
        "Zalo: synthetic_handle",
        "Facebook: synthetic_fb",
        "Portfolio: synthetic.example.invalid",
        "Website: synthetic.example.invalid",
        "🎂 Ngày sinh: 2000-05-06",
        "🎂 06/05/2000",
        "📍 Số 12 Đường Giả, Quận Giả",
        "🏠 12 Synthetic Lane",
        "⚤ Nữ",
    ],
)
def test_anonymize_removes_extended_vietnamese_and_icon_metadata(private_line: str) -> None:
    source = f"{private_line}\nKỹ năng: Python, PostgreSQL"
    assert anonymize(source, None) == "Kỹ năng: Python, PostgreSQL"


def test_local_identity_handles_leading_icons_and_temporary_address() -> None:
    text = "👤 Họ và tên: Nhân Vật Giả\n📍 Địa chỉ tạm trú: Phường Giả, Thành phố Giả\nKỹ năng: SQL"
    assert local_identity(text) == ("Nhân Vật Giả", "Phường Giả, Thành phố Giả")


@pytest.mark.parametrize(
    "restricted_line",
    [
        "Mã số thuế: 9900000001",
        "Mã số thuế cá nhân: SYNTH-TAX-02",
        "MST: 9900000001",
        "MST 9900000001",
        "Tax ID: SYNTH-TAX-01",
        "BHXH: 9900000002",
        "BHXH 9900000002",
        "Số bảo hiểm xã hội: 9900000002",
        "BHYT: ZZ999000000",
        "Bảo hiểm y tế: ZZ999000000",
        "Social insurance: 9900000002",
        "🆔 CCCD: SYNTHETIC",
    ],
)
def test_prepare_cv_fails_closed_on_tax_and_insurance_identifiers(restricted_line: str) -> None:
    with pytest.raises(CVPrivacyError):
        prepare_cv_for_ai(f"[TÊN]\nKỹ năng: Kế toán\n{restricted_line}", None)


def test_professional_tax_and_insurance_experience_is_not_blocked() -> None:
    text = (
        "Mục tiêu nghề nghiệp\n"
        "Chuyên viên C&B và tư vấn thuế với 4 năm kinh nghiệm kê khai thuế GTGT, "
        "xử lý hồ sơ bảo hiểm xã hội và bảo hiểm y tế cho doanh nghiệp.\n"
        "Kỹ năng: Excel, MISA, tax accounting"
    )
    cleaned = prepare_cv_for_ai(text, None)
    assert "kê khai thuế GTGT" in cleaned
    assert "tax accounting" in cleaned


@pytest.mark.parametrize(
    "header",
    [
        "TopCV - Nhân Vật Giả - Lập trình viên Python",
        "CV - Nhân Vật Giả",
        "Resume: Nhân Vật Giả",
        "Hồ sơ ứng tuyển - Nhân Vật Giả",
    ],
)
def test_prepare_cv_masks_name_after_board_or_cv_prefix_without_hiding_role(header: str) -> None:
    text = (
        f"{header}\n"
        "Mục tiêu nghề nghiệp\n"
        "Tôi là Nhân Vật Giả, mong muốn vị trí Lập trình viên Python.\n"
        "Kỹ năng: Python, FastAPI"
    )
    cleaned = prepare_cv_for_ai(text, None)
    assert "Nhân Vật Giả" not in cleaned
    assert "[TÊN]" in cleaned
    assert "Lập trình viên Python" in cleaned
    assert "FastAPI" in cleaned
