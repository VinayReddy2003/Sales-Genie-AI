def test_batch_missing_and_empty_details(client, created):
    lid = created['lead_id']
    r = client.get('/api/analytics/lead-details', params={'lead_ids': [lid, 999999, lid]})
    assert r.status_code == 200, r.text
    assert r.json() == {'items': {str(lid): {'score': None, 'drafts': 0,
                        'conversations': 0, 'activities': 0}}, 'missing_lead_ids': [999999]}


def test_batch_latest_score_and_counts(client, created):
    from app.main import app
    from app.database import get_db
    from app.models.lead_score import LeadScore
    from app.models.outreach_campaign import OutreachCampaign
    from app.models.sales_interaction import SalesInteraction, CRMActivity
    from datetime import datetime, timezone
    lid = created['lead_id']
    session = app.dependency_overrides[get_db]()
    db = next(session)
    try:
        stamp = datetime(2026, 1, 1, tzinfo=timezone.utc)
        for score in (40, 80):
            db.add(LeadScore(lead_id=lid, score=score, priority_band='High', factors=[],
                conversion_probability=.6, prediction_mode='demo_ml', model_version='test',
                recommended_action='Follow up', recommendation_reason='Test',
                recommendation_priority='High', supporting_factors=[],
                suggested_outreach_goal='Follow-up', created_at=stamp))
        for i in range(21):
            db.add(OutreachCampaign(lead_id=lid, email_subject='Test', email_content='Test',
                tone='Professional', communication_goal='Introduction', email_length='Medium',
                provider='mock', is_mock=True))
        db.add(SalesInteraction(lead_id=lid, meeting_type='Discovery Call', transcript='Test',
            summary_json='{}', engine='mock'))
        db.add(CRMActivity(lead_id=lid, kind='note', subject='Test'))
        db.commit()
    finally:
        session.close()
    r = client.get('/api/analytics/lead-details', params={'lead_ids': [lid]})
    assert r.status_code == 200, r.text
    item = r.json()['items'][str(lid)]
    assert item['score']['score'] == 80
    assert item['score']['conversion_probability'] == .6
    assert item['drafts'] == 21
    assert item['conversations'] == item['activities'] == 1
    assert client.get(f'/api/scoring/{lid}').json()['score'] == item['score']['score']


def test_batch_limit_and_auth(client):
    assert client.get('/api/analytics/lead-details').status_code == 422
    assert client.get('/api/analytics/lead-details', params={'lead_ids': list(range(1, 102))}).status_code == 422
    client.headers.pop('Authorization', None)
    assert client.get('/api/analytics/lead-details', params={'lead_ids': [1]}).status_code == 401
