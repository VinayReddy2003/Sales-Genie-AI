def test_latency_pagination_and_total(client, created):
    for i in range(3):
        response = client.post('/api/leads', json={
            'company_name': f'Latency Test Company {i}',
            'contact_name': f'Latency Contact {i}',
            'email': f'latency{i}@example.com', 'industry': 'Latency Test'})
        assert response.status_code == 201, response.text
    params = {'industry': 'Latency Test', 'page_size': 2}
    pages = [client.get('/api/leads', params={**params, 'page': p}) for p in (1,2,3)]
    assert all(r.status_code == 200 for r in pages)
    first, last, beyond = [r.json() for r in pages]
    assert [x['total'] for x in (first,last,beyond)] == [3,3,3]
    assert [len(x['items']) for x in (first,last,beyond)] == [2,1,0]
    assert len({x['lead_id'] for x in first['items'] + last['items']}) == 3
    empty = client.get('/api/leads', params={'industry':'No matching industry'}).json()
    assert empty['total'] == 0 and empty['items'] == []


def test_latency_full_terminal_page(client, created):
    for i in range(2):
        r = client.post('/api/leads', json={'company_name':f'Exact Page {i}',
            'email':f'exact{i}@example.com', 'industry':'Exact Page'})
        assert r.status_code == 201, r.text
    response = client.get('/api/leads', params={'industry':'Exact Page','page_size':2})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result['total'] == len(result['items']) == 2
