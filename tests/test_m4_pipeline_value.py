"""Milestone 4 pipeline value verification in isolated test databases."""
import pytest


def test_pipeline_value_unknown_and_update(client):
    response = client.post('/api/leads', json={'company_name': 'No value yet'})
    assert response.status_code == 201, response.text
    lead = response.json()
    assert lead['estimated_deal_value_inr'] is None
    summary = client.get('/api/analytics/summary').json()
    assert summary['open_pipeline_value_inr'] is None
    assert summary['open_pipeline_missing_values'] == 1
    path = f"/api/leads/{lead['lead_id']}"
    for amount in [100000, 0, None]:
        updated = client.patch(path, json={'estimated_deal_value_inr': amount})
        assert updated.status_code == 200, updated.text
        assert updated.json()['estimated_deal_value_inr'] == amount
        assert client.get('/api/analytics/summary').json()['open_pipeline_value_inr'] == amount


def test_pipeline_value_scope(client):
    rows = [('New', True, 40000), ('Qualified', True, 60000),
            ('Contacted', True, None), ('Converted', True, 90000),
            ('New', False, 30000)]
    for i, (stage, active, amount) in enumerate(rows):
        response = client.post('/api/leads', json={'company_name': f'Value company {i}',
            'lead_status': stage, 'is_active': active, 'estimated_deal_value_inr': amount})
        assert response.status_code == 201, response.text
    for suffix in ['', '?active_only=true']:
        response = client.get('/api/analytics/summary' + suffix)
        assert response.status_code == 200, response.text
        data = response.json()
        assert data['open_pipeline_value_inr'] == 100000
        assert data['open_pipeline_leads'] == 3
        assert data['open_pipeline_known_values'] == 2
        assert data['open_pipeline_missing_values'] == 1


@pytest.mark.parametrize('value', [-1, 1000000001, 12.5])
def test_invalid_pipeline_value(client, value):
    response = client.post('/api/leads', json={'company_name': 'Invalid amount',
        'estimated_deal_value_inr': value})
    assert response.status_code == 422, response.text
