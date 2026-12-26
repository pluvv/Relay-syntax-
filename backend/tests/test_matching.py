from uuid import uuid4
from app.domain import Report
from app.matching import suggest_related


def make_report(title, description, category="facilities", location="North block"):
    return Report(id=uuid4(), title=title, description=description, category=category, location_label=location)


def test_related_reports_include_explanations():
    source = make_report("Water near stairwell", "Water is leaking near the north stairwell landing.")
    candidate = make_report("Wet floor by stairs", "Water has collected beside the stairwell.")
    result = suggest_related(source, [candidate])
    assert len(result) == 1
    assert result[0].report_id == str(candidate.id)
    assert result[0].score > 0
    assert result[0].reasons


def test_unrelated_report_not_suggested():
    source = make_report("Water near stairwell", "Water is leaking near the north stairwell landing.")
    candidate = make_report("Library projector", "Projector remote is missing in lecture room.", "equipment", "South block")
    assert suggest_related(source, [candidate]) == []


def test_shared_metadata_alone_does_not_create_a_lead():
    source = make_report("Leaking pipe above corridor", "Water is dripping from a damaged pipe.")
    candidate = make_report("Broken ceiling light", "The corridor light fitting has stopped working.")
    assert suggest_related(source, [candidate]) == []


def test_same_building_and_category_are_only_weak_support():
    source = make_report("Leaking pipe above corridor", "Water is dripping from a damaged pipe.")
    candidate = make_report("Broken ceiling light", "The corridor light fitting has stopped working.")
    result = suggest_related(source, [candidate])
    assert result == []
