from datetime import timedelta
from uuid import uuid4
from app.domain import Report, ReportStatus, utc_now
from app.sentinel import investigate


def make_report(title, description, location="North block · Level 2", category="Facilities", created_at=None):
    return Report(id=uuid4(), title=title, description=description, category=category,
                  location_label=location, status=ReportStatus.RECEIVED,
                  created_at=created_at or utc_now())


def test_sentinel_explains_signals_without_claiming_causation():
    source = make_report("Water leak by stairwell", "Water is spreading beside the north stairwell.")
    candidate = make_report("Damp stairwell wall", "A wet patch is visible beside the stairwell.")
    result = investigate(source, [source, candidate])
    assert result["engine"] == "SENTINEL-rules-v0"
    assert result["leads"][0]["report_id"] == str(candidate.id)
    assert any("same location" in item.lower() for item in result["leads"][0]["evidence"])
    assert "not verified relationships" in result["notice"]
    assert result["method"]["score_is_probability"] is False


def test_sentinel_does_not_invent_a_link_without_any_overlap():
    source = make_report("Broken projector in room", "Display device will not power on.", "East lab", "Equipment")
    candidate = make_report("Overflowing bin outside", "Waste container needs collection.", "West courtyard", "Sanitation")
    result = investigate(source, [source, candidate])
    assert result["leads"] == []


def test_sentinel_flags_time_as_context_not_proof():
    now = utc_now()
    source = make_report("Water leak by stairwell", "Water beside stairwell.", created_at=now)
    candidate = make_report("Ceiling stain by stairwell", "Water mark on ceiling.", created_at=now - timedelta(days=2))
    result = investigate(source, [source, candidate])
    assert any("within seven days" in item for item in result["leads"][0]["evidence"])
    assert result["leads"][0]["limitations"]
