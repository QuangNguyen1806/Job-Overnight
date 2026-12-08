from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace as N

from sqlalchemy.exc import OperationalError

from app.models import LaborLookup
from app.services.labor_lookup_cache import CachedLaborProvider, lookup_key

CLEAN = {'compliant': True, 'status': 'no_recorded_recent_violations'}
FAILED = {'compliant': None, 'status': 'unavailable', 'detail': 'Lookup failed'}


def counting(result):
    calls = []

    def provider(company):
        calls.append(company)
        return result
    return provider, calls


def cached(db, provider, **kwargs):
    # The test session stands in for SessionLocal; its savepoint is rolled back afterwards.
    return CachedLaborProvider(provider, session_factory=lambda: nullcontext(db), **kwargs)


def test_key_ignores_case_and_spacing():
    assert lookup_key(N(name='  Acme   Corp ', state='ca')) == lookup_key(N(name='acme corp', state='CA')) == 'acme corp|CA'
    assert lookup_key(N(name='', state='CA')) is None


def test_second_lookup_is_served_from_the_table(db):
    provider, calls = counting(CLEAN)
    labor = cached(db, provider)
    assert labor(N(name='Acme Corp', state='CA')) == CLEAN
    assert labor(N(name='ACME corp', state='ca')) == CLEAN
    assert len(calls) == 1
    assert db.get(LaborLookup, 'acme corp|CA').result == CLEAN


def test_saved_answer_survives_a_new_provider_instance(db):
    first, _ = counting(CLEAN)
    cached(db, first)(N(name='Acme', state='NY'))
    second, calls = counting(FAILED)
    # Like a backend restart: a fresh wrapper still finds the saved answer.
    assert cached(db, second)(N(name='Acme', state='NY')) == CLEAN
    assert calls == []


def test_failed_lookups_are_not_saved(db):
    provider, calls = counting(FAILED)
    labor = cached(db, provider)
    labor(N(name='Acme', state='NY'))
    labor(N(name='Acme', state='NY'))
    assert len(calls) == 2
    assert db.get(LaborLookup, 'acme|NY') is None


def test_expired_answer_is_fetched_again_and_replaced(db):
    db.add(LaborLookup(lookup_key='acme|NY', result=FAILED | {'status': 'insufficient_data'},
                       fetched_at=datetime.now(timezone.utc) - timedelta(days=8)))
    db.flush()
    provider, calls = counting(CLEAN)
    assert cached(db, provider)(N(name='Acme', state='NY')) == CLEAN
    assert len(calls) == 1
    db.expire_all()
    assert db.get(LaborLookup, 'acme|NY').result == CLEAN


def test_broken_cache_still_returns_the_live_answer():
    def broken():
        raise OperationalError('select', {}, Exception('database is down'))
    provider, calls = counting(CLEAN)
    assert CachedLaborProvider(provider, session_factory=broken)(N(name='Acme', state='NY')) == CLEAN
    assert len(calls) == 1
