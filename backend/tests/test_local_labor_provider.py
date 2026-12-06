
import sqlite3

from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from app.services.local_labor_compliance_provider import (
    LocalLaborComplianceProvider
)


@pytest.fixture
def labor_db(tmp_path):

    path = tmp_path / "labor.db"

    recent = (
        date.today() - timedelta(days=365)
    ).isoformat()

    old = (
        date.today() - timedelta(days=365 * 8)
    ).isoformat()

    connection = sqlite3.connect(path)

    connection.execute("""
        CREATE TABLE labor_records (
            case_id INTEGER PRIMARY KEY,
            legal_name TEXT,
            trade_name TEXT,
            normalized_legal_name TEXT,
            normalized_trade_name TEXT,
            city TEXT,
            state TEXT,
            violation_count INTEGER,
            back_wages_cents INTEGER,
            penalty_cents INTEGER,
            affected_employees INTEGER,
            findings_start_date TEXT,
            findings_end_date TEXT
        )
    """)

    connection.executemany("""
        INSERT INTO labor_records
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        (
            1, "Acme Inc.", "Acme",
            "acme", "acme",
            "New York", "NY",
            2, 150000, 25000, 1,
            recent, recent
        ),
        (
            2, "Clean Company LLC", "Clean Company",
            "clean company", "clean company",
            "Boston", "MA",
            0, 0, 0, 0,
            recent, recent
        ),
        (
            3, "Old Company Inc.", "Old Company",
            "old company", "old company",
            "Austin", "TX",
            5, 300000, 0, 2,
            old, old
        ),
        (
            4, "Unrelated Foods Inc.",
            "Acme Restaurant",
            "unrelated foods", "acme restaurant",
            "Chicago", "IL",
            20, 500000, 0, 5,
            recent, recent
        ),
        (
            5, "Undated Corp.", "Undated",
            "undated", "undated",
            "Miami", "FL",
            3, 100000, 0, 1,
            None, None
        )
    ])

    connection.commit()
    connection.close()

    return path


def company(name):
    return SimpleNamespace(name=name, state=None)


def test_recent_violations(labor_db):
    provider = LocalLaborComplianceProvider(labor_db)

    result = provider(company("Acme"))

    assert result["compliant"] is False
    assert result["violation_cases"] == [1]
    assert result["total_violations"] == 2
    assert result["back_wages"] == 1500.0
    assert result["penalties"] == 250.0


def test_clean_recent_case(labor_db):
    provider = LocalLaborComplianceProvider(labor_db)

    result = provider(company("Clean Company"))

    assert result["compliant"] is True


def test_unknown_company(labor_db):
    provider = LocalLaborComplianceProvider(labor_db)

    result = provider(company("Nonexistent Company"))

    assert result["compliant"] is None
    assert result["status"] == "no_matching_records"


def test_old_cases(labor_db):
    provider = LocalLaborComplianceProvider(labor_db)

    result = provider(company("Old Company"))

    assert result["compliant"] is None
    assert result["violation_cases"] == []
    assert result["status"] == "no_recent_records"


def test_unrelated_company_excluded(labor_db):
    provider = LocalLaborComplianceProvider(labor_db)

    result = provider(company("Acme"))

    assert result["cases_checked"] == 1
    assert 4 not in result["violation_cases"]


def test_alias_matching(labor_db):
    provider = LocalLaborComplianceProvider(
        labor_db,
        aliases={
            "Acme Group": ["Acme Inc."]
        }
    )

    result = provider(company("Acme Group"))

    assert result["compliant"] is False
    assert result["violation_cases"] == [1]


def test_missing_database(tmp_path):
    provider = LocalLaborComplianceProvider(
        tmp_path / "missing.db"
    )

    result = provider(company("Acme"))

    assert result["compliant"] is None
    assert result["status"] == "unavailable"


def test_undated_violation(labor_db):
    provider = LocalLaborComplianceProvider(labor_db)

    result = provider(company("Undated"))

    assert result["compliant"] is None
    assert result["status"] == "insufficient_data"

def test_local_provider_selection(monkeypatch, labor_db):
    from app.services.labor_compliance_provider import (
        labor_provider_from_env
    )

    monkeypatch.setenv("LABOR_PROVIDER", "local")
    monkeypatch.setenv("LABOR_DB_PATH", str(labor_db))
    monkeypatch.delenv("DOL_API_KEY", raising=False)

    provider = labor_provider_from_env()

    assert isinstance(
        provider,
        LocalLaborComplianceProvider
    )