from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def make_report():
    return client.post('/api/reports', json={
        'title': 'Verification gate test leak',
        'description': 'Water ingress reported beside the verification test stairwell.',
        'category': 'Facilities', 'location_label': 'Verification test building'
    }).json()


def move_to_verification(report_id):
    for status in ['under_review', 'accepted', 'in_progress', 'awaiting_verification']:
        response = client.post(f'/api/reports/{report_id}/status', json={
            'status': status, 'note': 'Test workflow transition'
        })
        assert response.status_code == 200


def test_verified_status_cannot_be_set_through_generic_status_endpoint():
    report = make_report()
    move_to_verification(report['id'])
    response = client.post(f"/api/reports/{report['id']}/status", json={
        'status': 'verified', 'note': 'Trying to skip evidence'
    })
    assert response.status_code == 409
    assert 'verification endpoint' in response.json()['detail']


def test_verification_requires_structured_evidence_details():
    report = make_report()
    move_to_verification(report['id'])
    missing = client.post(f"/api/reports/{report['id']}/verify", json={
        'evidence_kind': 'on_site_inspection', 'evidence_details': 'looks okay'
    })
    assert missing.status_code == 422
    valid = client.post(f"/api/reports/{report['id']}/verify", json={
        'evidence_kind': 'on_site_inspection',
        'evidence_details': 'Coordinator inspected the affected area and confirmed the floor and ceiling were dry.'
    })
    assert valid.status_code == 200
    assert valid.json()['status'] == 'verified'
    audit = client.get(f"/api/reports/{report['id']}/audit").json()
    assert any('Verification evidence (on_site_inspection)' in event['detail'] for event in audit)


def test_verification_is_rejected_before_work_is_awaiting_verification():
    report = make_report()
    response = client.post(f"/api/reports/{report['id']}/verify", json={
        'evidence_kind': 'reporter_follow_up',
        'evidence_details': 'Reporter says the issue appears to be resolved now.'
    })
    assert response.status_code == 409
