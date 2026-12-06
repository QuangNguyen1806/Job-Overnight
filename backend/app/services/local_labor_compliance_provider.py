
import logging
import sqlite3

from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from app.utils.company_names import normalize_company_name


logger = logging.getLogger(__name__)


class LocalLaborComplianceProvider:

    SOURCE = "DOL WHD Local Dataset"

    def __init__(
        self,
        db_path,
        lookback_years=5,
        aliases=None
    ):
        self.db_path = Path(db_path).expanduser()
        self.lookback_years = lookback_years

        self.aliases = {
            normalize_company_name(name): {
                normalize_company_name(alias)
                for alias in names
                if normalize_company_name(alias)
            }
            for name, names in (aliases or {}).items()
        }

    def _connect(self):
        if not self.db_path.is_file():
            raise FileNotFoundError(self.db_path)

        connection = sqlite3.connect(
            self.db_path.resolve().as_uri() + "?mode=ro",
            uri=True
        )

        connection.row_factory = sqlite3.Row

        return connection

    def _query(self, company):
        name = normalize_company_name(company.name)

        if not name:
            raise ValueError("Company name is missing")

        names = sorted(
            {name} | self.aliases.get(name, set())
        )

        placeholders = ", ".join("?" for _ in names)

        query = f"""
            SELECT
                case_id,
                legal_name,
                trade_name,
                city,
                state,
                violation_count,
                back_wages_cents,
                penalty_cents,
                affected_employees,
                findings_start_date,
                findings_end_date
            FROM labor_records
            WHERE (
                normalized_legal_name IN ({placeholders})
                OR normalized_trade_name IN ({placeholders})
            )
            ORDER BY findings_end_date DESC
        """

        with closing(self._connect()) as connection:
            rows = connection.execute(
                query,
                names + names
            ).fetchall()

        return [dict(row) for row in rows]

    def __call__(self, company):

        try:
            rows = self._query(company)

        except Exception:
            logger.exception("Local labor lookup failed")

            return {
                "compliant": None,
                "source": self.SOURCE,
                "status": "unavailable",
                "detail": "Labor database lookup failed"
            }

        since = (
            date.today()
            - timedelta(days=365 * self.lookback_years)
        ).isoformat()

        violations = []
        unknown = []
        recent_cases = []

        for row in rows:

            end_date = row["findings_end_date"]
            start_date = row["findings_start_date"]
            count = row["violation_count"]

            if not end_date:
                # A recent start date still establishes
                # that a positive case overlaps the window.
                if start_date and start_date >= since:
                    if count is not None and count > 0:
                        violations.append(row)
                    recent_cases.append(row)

                if count is None or count > 0:
                    unknown.append(row)

                continue

            if end_date < since:
                continue

            recent_cases.append(row)

            if count is None:
                unknown.append(row)

            elif count > 0:
                violations.append(row)

        if violations:
            compliant = False
            status = "violations_found"

        elif unknown:
            compliant = None
            status = "insufficient_data"

        elif not rows:
            compliant = None
            status = "no_matching_records"

        elif not recent_cases:
            compliant = None
            status = "no_recent_records"

        else:
            compliant = True
            status = "no_recorded_recent_violations"

        back_wages_complete = all(
            row["back_wages_cents"] is not None
            for row in violations
        )

        penalties_complete = all(
            row["penalty_cents"] is not None
            for row in violations
        )

        back_wages = (
            sum(row["back_wages_cents"] for row in violations)
            / 100
            if back_wages_complete
            else None
        )

        penalties = (
            sum(row["penalty_cents"] for row in violations)
            / 100
            if penalties_complete
            else None
        )

        return {
            "compliant": compliant,
            "source": self.SOURCE,
            "status": status,
            "lookback_years": self.lookback_years,
            "cases_checked": len(rows),
            "recent_cases": len(recent_cases),
            "unknown_cases": len(unknown),

            "violation_cases": [
                row["case_id"]
                for row in violations
            ],

            "total_violations": sum(
                row["violation_count"]
                for row in violations
            ),

            "back_wages": back_wages,
            "penalties": penalties,

            "detail": (
                "Assessment is limited to recorded WHD "
                "enforcement actions for matched employers."
            )
        }
