import pytest
from app.domain import ReportStatus, validate_transition


def test_received_can_enter_review():
    validate_transition(ReportStatus.RECEIVED, ReportStatus.UNDER_REVIEW)


def test_received_cannot_be_verified_directly():
    with pytest.raises(ValueError):
        validate_transition(ReportStatus.RECEIVED, ReportStatus.VERIFIED)


def test_in_progress_requires_verification_stage():
    with pytest.raises(ValueError):
        validate_transition(ReportStatus.IN_PROGRESS, ReportStatus.VERIFIED)
