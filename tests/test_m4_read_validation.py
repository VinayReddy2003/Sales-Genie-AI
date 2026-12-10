"""Verify cached response validation keeps original input and output rules."""
from datetime import datetime, timezone
import pytest
from pydantic import ValidationError
from app.schemas.lead import LeadCreate, LeadUpdate, LeadRead, _validated_read_email


def read(email):
    now = datetime.now(timezone.utc)
    return LeadRead(company_name='Cache test', lead_id=1, created_at=now,
                    updated_at=now, email=email)


def test_read_email_cache_preserves_normalization():
    _validated_read_email.cache_clear()
    raw = '  M4-CACHE@example.org  '
    expected = LeadCreate(company_name='Cache test', email=raw).email
    assert read(raw).email == expected
    assert read(raw).email == expected
    info = _validated_read_email.cache_info()
    assert info.hits >= 1 and info.misses == 1 and info.maxsize == 2048
    assert read(None).email is None


def test_invalid_email_still_rejected_on_read_and_write():
    for _ in range(2):
        with pytest.raises(ValidationError):
            read('not-an-email')
    with pytest.raises(ValidationError):
        LeadCreate(company_name='Cache test', email='not-an-email')
    with pytest.raises(ValidationError):
        LeadUpdate(email='not-an-email')
    for schema in (LeadRead, LeadCreate, LeadUpdate):
        variants = schema.model_json_schema()['properties']['email']['anyOf']
        assert any(x.get('format') == 'email' for x in variants)
