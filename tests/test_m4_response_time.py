def test_response_time_initial_and_exclusions(client):
    r = client.get('/api/analytics/response-time')
    assert r.status_code == 200
    assert r.json()['sample_count'] == 0
    assert r.json()['average_ms'] is None
    assert client.get('/health').status_code == 200
    assert client.get('/api/auth/me').status_code == 200
    assert client.get('/api/leads/999999').status_code == 404
    assert client.get('/api/analytics/response-time').json()['sample_count'] == 0


def test_response_time_records_success(client):
    baseline = client.get('/api/analytics/response-time').json()['sample_count']
    assert client.get('/api/leads').status_code == 200
    assert client.get('/api/analytics/summary').status_code == 200
    data = client.get('/api/analytics/response-time').json()
    assert data['sample_count'] == baseline + 2
    assert data['average_ms'] >= 0
    assert data['p95_ms'] >= data['average_ms']
    assert client.get('/api/analytics/response-time').json() == data


def test_response_time_auth(client):
    client.headers.pop('Authorization', None)
    assert client.get('/api/analytics/response-time').status_code == 401


def test_rolling_sample():
    from app.response_metrics import ResponseMetrics
    metrics = ResponseMetrics(limit=3)
    for value in [99, 2, 4, 6]:
        metrics.record(value)
    assert metrics.summary() == {
        'sample_count': 3, 'sample_limit': 3, 'average_ms': 4.0, 'p95_ms': 6
    }
