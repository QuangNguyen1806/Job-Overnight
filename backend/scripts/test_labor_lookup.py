import sys
import json

from pathlib import Path
from types import SimpleNamespace


BACKEND_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BACKEND_DIR))

from dotenv import load_dotenv

load_dotenv(BACKEND_DIR.parent / ".env")

from app.services.labor_compliance_provider import (
    labor_provider_from_env
)


provider = labor_provider_from_env()

if provider is None:
    raise RuntimeError("No labor provider configured")

print("Provider:", type(provider).__name__)

while True:
    name = input("\nEnter company name (or exit): ").strip()

    if name.lower() == "exit":
        break

    if not name:
        continue

    company = SimpleNamespace(
        name=name,
        state=None
    )

    result = provider(company)

    print(json.dumps(result, indent=4))