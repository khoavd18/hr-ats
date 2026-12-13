"""T56: Offline unit tests for interview time-conflict detection."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from app.services.recruitment import (
    InterviewSlot,
    _normalize_interviewers,
    detect_interview_conflicts,
)


def _slot(
    *,
    start_hour: int,
    duration_minutes: int = 60,
    owner_id=None,
    candidate_id=None,
    interviewers: tuple[str, ...] = (),
    result: str = "pending",
) -> InterviewSlot:
    start = datetime(2026, 12, 14, start_hour, 0, tzinfo=UTC)
    return InterviewSlot(
        interview_id=uuid4(),
        start=start,
        end=start + timedelta(minutes=duration_minutes),
        owner_id=owner_id or uuid4(),
        candidate_id=candidate_id or uuid4(),
        interviewers=_normalize_interviewers(interviewers),
        result=result,
    )


def test_detect_conflicts_for_shared_owner_candidate_or_interviewer():
    owner = uuid4()
    s1 = _slot(start_hour=9, duration_minutes=60, owner_id=owner)
    s2 = _slot(start_hour=9, duration_minutes=30, owner_id=owner)
    assert detect_interview_conflicts([s1, s2]) == {s1.interview_id, s2.interview_id}

    cand = uuid4()
    c1 = _slot(start_hour=10, duration_minutes=90, candidate_id=cand)
    c2 = _slot(start_hour=11, duration_minutes=30, candidate_id=cand)
    assert detect_interview_conflicts([c1, c2]) == {c1.interview_id, c2.interview_id}

    i1 = _slot(start_hour=14, duration_minutes=60, interviewers=("  Nguyễn   An ",))
    i2 = _slot(start_hour=14, duration_minutes=45, interviewers=("nguyễn an", "Trần Bình"))
    assert detect_interview_conflicts([i1, i2]) == {i1.interview_id, i2.interview_id}


def test_adjacent_completed_or_disjoint_interviews_do_not_conflict():
    owner = uuid4()
    # Adjacent 09:00-10:00 and 10:00-11:00 must NOT conflict.
    a1 = _slot(start_hour=9, duration_minutes=60, owner_id=owner)
    a2 = _slot(start_hour=10, duration_minutes=60, owner_id=owner)
    assert detect_interview_conflicts([a1, a2]) == set()

    # Completed/non-pending interview overlapping a pending interview must NOT conflict.
    done = _slot(start_hour=9, duration_minutes=60, owner_id=owner, result="pass")
    pending = _slot(start_hour=9, duration_minutes=60, owner_id=owner, result="pending")
    assert detect_interview_conflicts([done, pending]) == set()

    # Disjoint owner, candidate, and interviewers overlapping in time must NOT conflict.
    d1 = _slot(start_hour=9, duration_minutes=60, interviewers=("Lan",))
    d2 = _slot(start_hour=9, duration_minutes=60, interviewers=("Minh",))
    assert detect_interview_conflicts([d1, d2]) == set()
