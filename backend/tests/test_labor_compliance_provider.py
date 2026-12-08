import json
from datetime import date, timedelta
from types import SimpleNamespace as N

import httpx

from app.services.labor_compliance_provider import DolLaborProvider, labor_provider_from_env
from app.services.labor_lookup_cache import CachedLaborProvider

RECENT = (date.today() - timedelta(days=365)).isoformat()
OLD = (date.today() - timedelta(days=365 * 8)).isoformat()


def provider(rows=None, status=200, seen=None):
    def handler(request):
        if seen is not None:
            seen.append(request)
        return httpx.Response(status, json={'data': rows or []})
    return DolLaborProvider('test-key', client=httpx.Client(transport=httpx.MockTransport(handler)))


def test_query_filters_by_name_and_state_and_sends_key():
    seen = []
    provider(seen=seen)(N(name='Acme Corp', state='ca'))
    params = seen[0].url.params
    assert params['X-API-KEY'] == 'test-key'
    assert json.loads(params['filter_object']) == {'and': [
        {'or': [{'field': 'legal_name', 'operator': 'like', 'value': 'Acme Corp'},
                {'field': 'trade_nm', 'operator': 'like', 'value': 'Acme Corp'}]},
        {'field': 'st_cd', 'operator': 'eq', 'value': 'CA'}]}


def test_no_cases_is_compliant():
    assert provider([])(N(name='Acme', state=None))['compliant'] is True


def test_recent_violation_is_not_compliant():
    rows = [{'case_id': 1, 'case_violtn_cnt': 3, 'findings_end_date': RECENT, 'bw_atp_amt': '1500.5'}]
    result = provider(rows)(N(name='Acme', state=None))
    assert result['compliant'] is False
    assert result['violation_cases'] == [1]
    assert result['back_wages'] == 1500.5


def test_old_or_clean_cases_are_ignored():
    rows = [{'case_id': 1, 'case_violtn_cnt': 3, 'findings_end_date': OLD},
            {'case_id': 2, 'case_violtn_cnt': 0, 'findings_end_date': RECENT}]
    assert provider(rows)(N(name='Acme', state=None))['compliant'] is True


def test_failed_lookup_is_unknown_not_an_exception():
    assert provider(status=403)(N(name='Acme', state=None))['compliant'] is None


def test_provider_only_when_key_is_set(monkeypatch):
    monkeypatch.setenv("LABOR_PROVIDER", "api")
    monkeypatch.delenv('DOL_API_KEY', raising=False)
    assert labor_provider_from_env() is None
    monkeypatch.setenv('DOL_API_KEY', 'k')
    cached = labor_provider_from_env()
    assert isinstance(cached, CachedLaborProvider) and isinstance(cached.provider, DolLaborProvider)
    monkeypatch.setenv('LABOR_CACHE_DAYS', '0')
    assert isinstance(labor_provider_from_env(), DolLaborProvider)


def test_missing_end_date_falls_back_to_start_date():
    rows = [{'case_id': 1, 'case_violtn_cnt': 2, 'findings_end_date': None, 'findings_start_date': RECENT}]
    assert provider(rows)(N(name='Acme', state=None))['compliant'] is False


def test_undated_violation_means_review():
    rows = [{'case_id': 1, 'case_violtn_cnt': 34, 'findings_end_date': None, 'findings_start_date': None}]
    assert provider(rows)(N(name='Acme', state=None))['compliant'] is None


def test_rate_limited_lookup_means_review():
    assert provider(status=429)(N(name='Acme', state=None))['compliant'] is None


def test_result_reports_status_violations_and_penalties():
    rows = [{'case_id': 1, 'case_violtn_cnt': 3, 'findings_end_date': RECENT, 'bw_atp_amt': '100', 'cmp_assd': '250'},
            {'case_id': 2, 'case_violtn_cnt': 2, 'findings_end_date': RECENT, 'cmp_assd': None}]
    result = provider(rows)(N(name='Acme', state=None))
    assert result['status'] == 'violations_found'
    assert (result['total_violations'], result['penalties']) == (5, 250.0)


def test_status_separates_no_match_from_a_clean_record():
    assert provider([])(N(name='Acme', state=None))['status'] == 'no_matching_records'
    rows = [{'case_id': 2, 'case_violtn_cnt': 0, 'findings_end_date': RECENT}]
    assert provider(rows)(N(name='Acme', state=None))['status'] == 'no_recorded_recent_violations'
    assert provider(status=429)(N(name='Acme', state=None))['status'] == 'unavailable'


def test_no_content_answer_means_no_matching_records_not_a_failure():
    labor = DolLaborProvider('k', client=httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(204))))
    result = labor(N(name='DriveWealth', state=None))
    assert result['status'] == 'no_matching_records'
    assert result['cases_checked'] == 0
