from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def create(title, location):
    return client.post('/api/reports', json={
        'title': title,
        'description': 'This is a sufficiently detailed synthetic report for relationship review.',
        'category': 'Facilities', 'location_label': location
    }).json()


def test_coordinator_can_record_and_retrieve_relationship_decision():
    source = create('Relationship review source report', 'Review building A')
    candidate = create('Relationship review candidate report', 'Review building A')
    response = client.post(
        f"/api/reports/{source['id']}/relationships/{candidate['id']}/review",
        json={'decision': 'related', 'rationale': 'Both original reports describe water ingress in the same corridor.'}
    )
    assert response.status_code == 200
    assert response.json()['decision'] == 'related'
    reviews = client.get(f"/api/reports/{candidate['id']}/relationships").json()
    assert any(item['id'] == response.json()['id'] for item in reviews)


def test_relationship_review_requires_rationale():
    source = create('Relationship rationale source', 'Review building B')
    candidate = create('Relationship rationale candidate', 'Review building B')
    response = client.post(
        f"/api/reports/{source['id']}/relationships/{candidate['id']}/review",
        json={'decision': 'not_related', 'rationale': 'No'}
    )
    assert response.status_code == 422


def test_report_cannot_be_related_to_itself():
    source = create('Self relationship test report', 'Review building C')
    response = client.post(
        f"/api/reports/{source['id']}/relationships/{source['id']}/review",
        json={'decision': 'related', 'rationale': 'A report cannot be linked to itself in this system.'}
    )
    assert response.status_code == 400
