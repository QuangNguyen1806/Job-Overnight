import json
import os
from datetime import date, timedelta

import httpx

WHD_ENFORCEMENT_URL = "https://apiprod.dol.gov/v4/get/WHD/enforcement/json"
FIELDS = "case_id,legal_name,trade_nm,st_cd,findings_start_date,findings_end_date,case_violtn_cnt,bw_atp_amt"


class DolLaborProvider:
    """Checks a company against the DOL Wage and Hour Division enforcement data.

    Returns {'compliant': False} if WHD found violations in a case that ended within
    lookback_years, {'compliant': True} if it found none, and {'compliant': None} if the
    lookup failed (including rate limiting) or a violation case has no dates, so the job
    goes to review instead of being silently passed or failed.
    """

    def __init__(self, api_key, lookback_years=5, client=None):
        self.api_key = api_key
        self.lookback_years = lookback_years
        self.client = client or httpx.Client(timeout=10)

    def _query(self, company):
        name = (company.name or "").strip()
        # The API answers 502 to "eq" on name fields, so names are matched with "like".
        filters = [{"or": [
            {"field": "legal_name", "operator": "like", "value": name},
            {"field": "trade_nm", "operator": "like", "value": name},
        ]}]
        if company.state:
            filters.append({"field": "st_cd", "operator": "eq", "value": company.state.upper()})
        response = self.client.get(WHD_ENFORCEMENT_URL, params={
            "X-API-KEY": self.api_key,
            "limit": 1000,
            "fields": FIELDS,
            "filter_object": json.dumps({"and": filters}),
        })
        response.raise_for_status()
        body = response.json()
        rows = body.get("data", []) if isinstance(body, dict) else body
        if not isinstance(rows, list):
            raise ValueError("unexpected WHD response shape")
        return rows

    def __call__(self, company):
        try:
            rows = self._query(company)
        except Exception:
            return {"compliant": None, "source": "DOL WHD", "detail": "Lookup failed"}
        since = (date.today() - timedelta(days=365 * self.lookback_years)).isoformat()
        violations, undated = [], []
        for row in rows:
            if not isinstance(row, dict) or float(row.get("case_violtn_cnt") or 0) <= 0:
                continue
            # Some cases have no end date; fall back to the start date.
            found = str(row.get("findings_end_date") or row.get("findings_start_date") or "")[:10]
            if not found:
                undated.append(row)
            elif found >= since:
                violations.append(row)
        # Violations with no date at all cannot be placed in the window, so they mean review.
        compliant = False if violations else None if undated else True
        return {
            "compliant": compliant,
            "source": "DOL WHD",
            "cases_checked": len(rows),
            "violation_cases": [row.get("case_id") for row in violations],
            "back_wages": round(sum(float(row.get("bw_atp_amt") or 0) for row in violations), 2),
        }


def labor_provider_from_env():
    """The DOL provider when DOL_API_KEY is set, otherwise None (labor check skipped)."""
    key = os.getenv("DOL_API_KEY")
    return DolLaborProvider(key) if key else None
