"""Only synthetic identity and restricted-data markers cross the test boundaries."""

import pytest
from hr_ats_ai.embed import FakeEmbedder
from hr_ats_ai.llm import FakeLLM
from hr_ats_ai.parse import parse_cv
from hr_ats_ai.score import score_cv

from app.core.config import get_settings
from app.models import Candidate
from app.services.embeddings import embed_candidate


class RecordingFake(FakeLLM):
    def __init__(self):
        super().__init__()
        self.calls = []

    def complete_json(self, **kwargs):
        self.calls.append(kwargs)
        return super().complete_json(**kwargs)


@pytest.mark.parametrize("location_label", ["Địa chỉ", "Địa điểm", "Location", "City"])
def test_parse_identity_stays_local_and_professional_fields_still_parse(location_label):
    client = RecordingFake()
    text = (
        "Họ tên: Nhân Vật Giả\nNgày sinh: 2001-01-02\n"
        f"{location_label}: Địa điểm giả\nChức danh: Lập trình viên\nKỹ năng: Python, SQL"
    )
    result = parse_cv(text, client=client)
    assert len(client.calls) == 3
    for call in client.calls:
        assert all(
            marker not in call["user"]
            for marker in (
                "Nhân Vật Giả",
                "2001-01-02",
                "Địa điểm giả",
            )
        )
    assert result.parsed.full_name == "Nhân Vật Giả"
    assert result.parsed.location == "Địa điểm giả"
    assert result.parsed.skills == ["python", "sql"]


@pytest.mark.parametrize(
    "restricted",
    [
        "Passport: SYNTHETIC_PRIVATE_MARKER",
        "CCCD: SYNTHETIC_PRIVATE_MARKER",
        "Số tài khoản: SYNTHETIC_PRIVATE_MARKER",
        "Health: SYNTHETIC_PRIVATE_MARKER",
        "Tôi được chẩn đoán SYNTHETIC_PRIVATE_MARKER",
        "SYNTHETIC_PRIVATE_MARKER 000000000000",
    ],
)
@pytest.mark.parametrize("boundary", ["parse", "score", "embedding"])
def test_restricted_cv_fails_before_any_llm_call(restricted, boundary):
    client = RecordingFake()
    text = "[TÊN]\nKỹ năng: Python, SQL\n" + restricted
    with pytest.raises(ValueError) as error:
        if boundary == "parse":
            parse_cv(text, client=client)
        elif boundary == "score":
            score_cv(
                text,
                job_title="Python",
                job_description="",
                must_have=["Python"],
                nice_to_have=[],
                client=client,
            )
        else:

            class RecordingEmbedder(FakeEmbedder):
                def embed(self, texts):
                    client.calls.append(texts)
                    return super().embed(texts)

            person = Candidate(full_name="Nhân Vật Giả")
            embed_candidate(person, text, embedder=RecordingEmbedder(get_settings().embedding_dim))
    assert "SYNTHETIC_PRIVATE_MARKER" not in str(error.value)
    assert not client.calls


def test_legacy_scoring_text_is_redacted_again_before_provider_call():
    client = RecordingFake()
    score_cv(
        "Họ tên: Nhân Vật Giả\nNgày sinh: 2001-01-02\nĐịa chỉ: Địa điểm giả\nKỹ năng: Python",
        job_title="Python",
        job_description="",
        must_have=["Python"],
        nice_to_have=[],
        client=client,
    )
    assert len(client.calls) == 1
    assert all(
        marker not in client.calls[0]["user"]
        for marker in (
            "Nhân Vật Giả",
            "2001-01-02",
            "Địa điểm giả",
        )
    )


def test_provider_cannot_replace_local_identity():
    class InventedIdentity(FakeLLM):
        def complete_json(self, **kwargs):
            output = super().complete_json(**kwargs)
            if hasattr(output, "full_name"):
                return output.model_copy(
                    update={"full_name": "Tên bịa giả", "location": "Nơi bịa giả"}
                )
            return output

    result = parse_cv(
        "Họ tên: Nhân Vật Giả\nĐịa chỉ: Địa điểm giả\nKỹ năng: Python", client=InventedIdentity()
    )
    assert result.parsed.full_name == "Nhân Vật Giả" and result.parsed.location == "Địa điểm giả"


@pytest.mark.parametrize("heading", ["CURRICULUM VITAE", "Software Engineer", "[TÊN]"])
@pytest.mark.parametrize("boundary", ["parse", "score", "embedding"])
def test_unlabeled_name_after_heading_never_reaches_provider(heading, boundary):
    client = RecordingFake()
    text = f"{heading}\nNhân Vật Giả\nKỹ năng: Python, SQL"
    if boundary == "parse":
        parse_cv(text, client=client)
    elif boundary == "score":
        score_cv(
            text,
            job_title="Python",
            job_description="",
            must_have=["Python"],
            nice_to_have=[],
            client=client,
        )
    else:

        class RecordingEmbedder(FakeEmbedder):
            def embed(self, texts):
                client.calls.extend({"user": value} for value in texts)
                return super().embed(texts)

        embed_candidate(
            Candidate(full_name=None),
            text,
            embedder=RecordingEmbedder(get_settings().embedding_dim),
        )
    assert client.calls
    assert all("Nhân Vật Giả" not in call["user"] for call in client.calls)
    assert all("Python" in call["user"] for call in client.calls)
