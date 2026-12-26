from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_investigation_endpoint_returns_explainable_non_causal_leads():
    first = client.post('/api/reports', json={
        'title': 'SENTINEL test water leak stairwell',
        'description': 'Water is pooling beside the north stairwell wall after rain.',
        'category': 'facilities', 'location_label': 'Sentinel test north block level 2'
    }).json()
    second = client.post('/api/reports', json={
        'title': 'SENTINEL test damp ceiling stairwell',
        'description': 'A wet stain appeared beside the stairwell after rainfall.',
        'category': 'facilities', 'location_label': 'Sentinel test north block level 2'
    }).json()
    response = client.get(f"/api/reports/{first['id']}/investigation")
    assert response.status_code == 200
    body = response.json()
    assert body['engine'] == 'SENTINEL-rules-v0'
    assert body['source_report_id'] == first['id']
    assert any(item['report_id'] == second['id'] for item in body['leads'])
    assert body['method']['score_is_probability'] is False
    assert 'not verified relationships' in body['notice']


def test_investigation_endpoint_returns_404_for_unknown_report():
    response = client.get('/api/reports/00000000-0000-0000-0000-000000000000/investigation')
    assert response.status_code == 404
