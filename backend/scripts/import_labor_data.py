
import csv
import sqlite3
import sys

from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BACKEND_DIR))

from app.utils.company_names import normalize_company_name


DATA_DIR = BACKEND_DIR / "data" / "labor"

RAW_DIR = Path.home() / "Documents" / "Projects" / "WHD_enforcement"

DB_PATH = DATA_DIR / "labor.db"
TEMP_PATH = DATA_DIR / "labor.tmp.db"

BATCH_SIZE = 5000


REQUIRED_COLUMNS = {
    "CASE_ID",
    "TRADE_NM",
    "LEGAL_NAME",
    "STREET_ADDR_1_TXT",
    "CTY_NM",
    "ST_CD",
    "ZIP_CD",
    "NAIC_CD",
    "NAICS_CODE_DESCRIPTION",
    "CASE_VIOLTN_CNT",
    "CMP_ASSD",
    "EE_VIOLTD_CNT",
    "BW_ATP_AMT",
    "EE_ATP_CNT",
    "FINDINGS_START_DATE",
    "FINDINGS_END_DATE",
    "FLSA_REPEAT_VIOLATOR",
    "LOAD_DT",
}


CREATE_TABLE = """
CREATE TABLE labor_records (
    case_id INTEGER PRIMARY KEY,
    trade_name TEXT,
    legal_name TEXT,
    normalized_trade_name TEXT,
    normalized_legal_name TEXT,
    street_address TEXT,
    city TEXT,
    state TEXT,
    zip_code TEXT,
    industry_code TEXT,
    industry_description TEXT,
    violation_count INTEGER,
    penalty_cents INTEGER,
    affected_employees INTEGER,
    back_wages_cents INTEGER,
    employees_owed_wages INTEGER,
    findings_start_date TEXT,
    findings_end_date TEXT,
    repeat_violator TEXT,
    loaded_at TEXT
)
"""


INSERT_SQL = """
INSERT INTO labor_records (
    case_id,
    trade_name,
    legal_name,
    normalized_trade_name,
    normalized_legal_name,
    street_address,
    city,
    state,
    zip_code,
    industry_code,
    industry_description,
    violation_count,
    penalty_cents,
    affected_employees,
    back_wages_cents,
    employees_owed_wages,
    findings_start_date,
    findings_end_date,
    repeat_violator,
    loaded_at
)
VALUES (
    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
)
ON CONFLICT(case_id) DO UPDATE SET
    trade_name = excluded.trade_name,
    legal_name = excluded.legal_name,
    normalized_trade_name = excluded.normalized_trade_name,
    normalized_legal_name = excluded.normalized_legal_name,
    street_address = excluded.street_address,
    city = excluded.city,
    state = excluded.state,
    zip_code = excluded.zip_code,
    industry_code = excluded.industry_code,
    industry_description = excluded.industry_description,
    violation_count = excluded.violation_count,
    penalty_cents = excluded.penalty_cents,
    affected_employees = excluded.affected_employees,
    back_wages_cents = excluded.back_wages_cents,
    employees_owed_wages = excluded.employees_owed_wages,
    findings_start_date = excluded.findings_start_date,
    findings_end_date = excluded.findings_end_date,
    repeat_violator = excluded.repeat_violator,
    loaded_at = excluded.loaded_at
WHERE
    excluded.loaded_at >= COALESCE(
        labor_records.loaded_at, ''
    )
"""


def clean_text(value):
    if value is None:
        return None

    value = str(value).strip()

    if value.upper() in {
        "",
        "NULL",
        "N/A",
        "NA",
        "NAT",
        "NAN",
        "NONE",
        "<NA>",
    }:
        return None

    return value

def parse_int(value):
    value = clean_text(value)

    if value is None:
        return None

    number = Decimal(value)

    if number != number.to_integral_value():
        raise ValueError(f"Invalid integer: {value}")

    return int(number)


def parse_cents(value):
    value = clean_text(value)

    if value is None:
        return None

    value = value.replace(",", "").replace("$", "")

    return int(
        (Decimal(value) * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


def parse_date(value):
    value = clean_text(value)

    if value is None:
        return None

    return datetime.fromisoformat(
        value.replace("Z", "+00:00")
    ).date().isoformat()


def parse_timestamp(value):
    value = clean_text(value)

    if value is None:
        return None

    return datetime.fromisoformat(
        value.replace("Z", "+00:00")
    ).isoformat()


def transform_row(row):
    case_id = parse_int(row["CASE_ID"])

    if case_id is None:
        raise ValueError("Missing CASE_ID")

    trade_name = clean_text(row["TRADE_NM"])
    legal_name = clean_text(row["LEGAL_NAME"])

    return (
        case_id,
        trade_name,
        legal_name,
        normalize_company_name(trade_name),
        normalize_company_name(legal_name),
        clean_text(row["STREET_ADDR_1_TXT"]),
        clean_text(row["CTY_NM"]),
        clean_text(row["ST_CD"]),
        clean_text(row["ZIP_CD"]),
        clean_text(row["NAIC_CD"]),
        clean_text(row["NAICS_CODE_DESCRIPTION"]),
        parse_int(row["CASE_VIOLTN_CNT"]),
        parse_cents(row["CMP_ASSD"]),
        parse_int(row["EE_VIOLTD_CNT"]),
        parse_cents(row["BW_ATP_AMT"]),
        parse_int(row["EE_ATP_CNT"]),
        parse_date(row["FINDINGS_START_DATE"]),
        parse_date(row["FINDINGS_END_DATE"]),
        clean_text(row["FLSA_REPEAT_VIOLATOR"]),
        parse_timestamp(row["LOAD_DT"]),
    )


def find_csv_files():
    return sorted(
        path for path in RAW_DIR.rglob("*")
        if path.is_file()
        and path.name.lower().endswith(
            (".csv", ",csv")
        )
    )


def import_data():
    files = find_csv_files()

    if not files:
        raise FileNotFoundError(
            f"No CSV files found in {RAW_DIR}"
        )

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    TEMP_PATH.unlink(missing_ok=True)

    connection = sqlite3.connect(TEMP_PATH)

    total = 0

    try:
        connection.execute(CREATE_TABLE)

        for path in files:
            print(f"\nImporting: {path.name}")

            with path.open(
                encoding="utf-8-sig",
                newline=""
            ) as file:

                reader = csv.DictReader(file)

                headers = set(reader.fieldnames or [])
                missing = REQUIRED_COLUMNS - headers

                if missing:
                    raise ValueError(
                        f"{path.name}: missing columns "
                        f"{sorted(missing)}"
                    )

                batch = []

                for row in reader:
                    try:
                        if None in row or any(
                            row.get(column) is None
                            for column in REQUIRED_COLUMNS
                        ):
                            raise ValueError(
                                "Unexpected CSV row length"
                            )

                        batch.append(transform_row(row))

                    except Exception as exc:
                        raise ValueError(
                            f"{path.name}, line "
                            f"{reader.line_num}: {exc}"
                        ) from exc

                    if len(batch) >= BATCH_SIZE:
                        connection.executemany(
                            INSERT_SQL,
                            batch
                        )

                        total += len(batch)
                        batch.clear()

                        print(
                            f"Processed {total:,} records"
                        )

                if batch:
                    connection.executemany(
                        INSERT_SQL,
                        batch
                    )

                    total += len(batch)

        print("\nCreating indexes...")

        connection.executescript("""
            CREATE INDEX idx_labor_legal_name
            ON labor_records(normalized_legal_name);

            CREATE INDEX idx_labor_trade_name
            ON labor_records(normalized_trade_name);

            CREATE INDEX idx_labor_end_date
            ON labor_records(findings_end_date);

            CREATE INDEX idx_labor_legal_date
            ON labor_records(
                normalized_legal_name,
                findings_end_date
            );

            CREATE INDEX idx_labor_trade_date
            ON labor_records(
                normalized_trade_name,
                findings_end_date
            );
        """)

        unique_cases = connection.execute(
            "SELECT COUNT(*) FROM labor_records"
        ).fetchone()[0]

        if unique_cases == 0:
            raise ValueError("No records imported")

        connection.commit()

        print(f"Processed rows: {total:,}")
        print(f"Unique cases: {unique_cases:,}")

    except Exception:
        connection.close()
        TEMP_PATH.unlink(missing_ok=True)
        raise

    else:
        connection.close()

        TEMP_PATH.replace(DB_PATH)

        size_mb = DB_PATH.stat().st_size / 1024**2

        print(f"\nDatabase created: {DB_PATH}")
        print(f"Database size: {size_mb:.2f} MB")


if __name__ == "__main__":
    import_data()
