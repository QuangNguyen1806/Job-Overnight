import json
import logging
import os
import time
from datetime import date, timedelta

import httpx

logger = logging.getLogger("app.labor")

WHD_ENFORCEMENT_URL = "https://apiprod.dol.gov/v4/get/WHD/enforcement/json"
FIELDS = "case_id,legal_name,trade_nm,st_cd,findings_start_date,findings_end_date,case_violtn_cnt,bw_atp_amt,cmp_assd"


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
        started = time.perf_counter()
        response = self.client.get(WHD_ENFORCEMENT_URL, params={
            "X-API-KEY": self.api_key,
            "limit": 1000,
            "fields": FIELDS,
            "filter_object": json.dumps({"and": filters}),
        })
        logger.info(
            "DOL labor lookup duration_ms=%.1f timeout_s=10",
            (time.perf_counter() - started) * 1000,
        )
        response.raise_for_status()
        # The API answers 204 with an empty body when no case matches the filter.
        if response.status_code == 204 or not response.content.strip():
            return []
        body = response.json()
        rows = body.get("data", []) if isinstance(body, dict) else body
        if not isinstance(rows, list):
            raise ValueError("unexpected WHD response shape")
        return rows

    def __call__(self, company):
        try:
            rows = self._query(company)
        except Exception:
            return {"compliant": None, "source": "DOL WHD", "status": "unavailable", "detail": "Lookup failed"}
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
        status = ("violations_found" if violations else "insufficient_data" if undated
                  else "no_matching_records" if not rows else "no_recorded_recent_violations")

        def total(field):
            return sum(float(row.get(field) or 0) for row in violations)

        return {
            "compliant": compliant,
            "source": "DOL WHD",
            "status": status,
            "lookback_years": self.lookback_years,
            "cases_checked": len(rows),
            "violation_cases": [row.get("case_id") for row in violations],
            "total_violations": int(total("case_violtn_cnt")),
            "back_wages": round(total("bw_atp_amt"), 2),
            "penalties": round(total("cmp_assd"), 2),
        }



def labor_provider_from_env():
    from pathlib import Path

    provider = os.getenv(
        "LABOR_PROVIDER", "api"
    ).strip().lower()

    if provider == "local":

        from app.services.local_labor_compliance_provider import (
            LocalLaborComplianceProvider
        )

        backend_dir = Path(__file__).resolve().parents[2]

        db_path = Path(
            os.getenv(
                "LABOR_DB_PATH",
                str(
                    backend_dir
                    / "data"
                    / "labor"
                    / "labor.db"
                )
            )
        ).expanduser()

        alias_path = Path(
            os.getenv(
                "LABOR_ALIAS_PATH",
                str(
                    backend_dir
                    / "data"
                    / "company_aliases.json"
                )
            )
        ).expanduser()

        aliases = {}

        if alias_path.is_file():
            with alias_path.open(encoding="utf-8") as file:
                aliases = json.load(file)

        lookback_years = int(
            os.getenv("LABOR_LOOKBACK_YEARS", "5")
        )

        return LocalLaborComplianceProvider(
            db_path=db_path,
            lookback_years=lookback_years,
            aliases=aliases
        )

    if provider == "api":
        key = os.getenv("DOL_API_KEY")
        if not key:
            return None
        api = DolLaborProvider(key, lookback_years=int(os.getenv("LABOR_LOOKBACK_YEARS", "5")))
        # Each company is asked about at most once per LABOR_CACHE_DAYS; 0 turns the cache off.
        cache_days = float(os.getenv("LABOR_CACHE_DAYS", "7"))
        if cache_days <= 0:
            return api
        from app.services.labor_lookup_cache import CachedLaborProvider
        return CachedLaborProvider(api, max_age=timedelta(days=cache_days))

    raise ValueError(
        f"Unsupported labor provider: {provider}"
    )

