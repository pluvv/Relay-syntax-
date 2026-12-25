from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_related_endpoint_explains_similarity_not_causation():
    a = client.post('/api/reports', json={
        'title': 'Leak beside north stairwell',
        'description': 'Water is pooling beside the north stairwell wall.',
        'category': 'facilities', 'location_label': 'North block level 2'
    }).json()
    b = client.post('/api/reports', json={
        'title': 'Damp wall near north stairs',
        'description': 'A wet patch is visible beside the stairwell.',
        'category': 'facilities', 'location_label': 'North block level 2'
    }).json()
    result = client.get(f"/api/reports/{a['id']}/related")
    assert result.status_code == 200
    body = result.json()
    assert body['method'] == 'lexical-jaccard-v1'
    assert 'not a verified shared cause' in body['notice']
    assert any(item['report_id'] == b['id'] and item['reasons'] for item in body['suggestions'])
