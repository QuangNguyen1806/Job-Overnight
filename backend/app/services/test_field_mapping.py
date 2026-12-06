
import json

from app.services.auto_fill_service import AutoFillService


service = AutoFillService()

user_id = input("Enter user ID: ").strip()

profile = service.retrieveProfileData(user_id)

application_fields = [
    {
        "id": "first_name",
        "label": "First Name",
        "type": "text",
        "tag": "input",
        "required": True,
        "options": [],
        "typeahead": False
    },
    {
        "id": "last_name",
        "label": "Last Name",
        "type": "text",
        "tag": "input",
        "required": True,
        "options": [],
        "typeahead": False
    },
    {
        "id": "email",
        "label": "Email",
        "type": "email",
        "tag": "input",
        "required": True,
        "options": [],
        "typeahead": False
    },
    {
        "id": "degree--0",
        "label": "Degree",
        "type": "text",
        "tag": "input",
        "role": "combobox",
        "required": True,
        "options": [
            "High School",
            "Bachelor's Degree",
            "Master's Degree",
            "Doctor of Philosophy (Ph.D.)"
        ],
        "typeahead": False
    }
]

mapped_fields = service.prepareFieldMappings(
    user_profile=profile,
    application_fields=application_fields
)

print("\nFinal mapping results:")

print(json.dumps(mapped_fields, indent=4))
