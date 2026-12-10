from types import SimpleNamespace as N
from unittest.mock import patch

from app.services.auto_fill_service import AutoFillService


@patch("app.services.auto_fill_service.generate_field_mapping")
def test_sensitive_labels_are_not_sent_to_ai(mock_generate):
    mock_generate.return_value = N(fields=[])

    service = AutoFillService()
    unresolved = [
        {"id": "1", "label": "Full name", "options": []},
        {
            "id": "2",
            "label": "Will you require sponsorship now or in the future?",
            "options": ["Yes", "No"],
        },
        {"id": "3", "label": "Race / Ethnicity", "options": ["Decline"]},
        {"id": "4", "label": "Email address", "options": []},
    ]

    profile = {
        "name": "Ada",
        "email": "ada@example.com",
        "application_preferences": {},
    }

    service.mapFieldsWithAI(profile, unresolved)

    mock_generate.assert_called_once()
    _profile, chunk = mock_generate.call_args[0]
    labels = {field["label"] for field in chunk}
    assert "Full name" in labels
    assert "Email address" in labels
    assert not any("sponsorship" in label.lower() for label in labels)
    assert not any("race" in label.lower() for label in labels)


@patch("app.services.auto_fill_service.generate_field_mapping")
def test_merged_chunk_for_small_forms(mock_generate):
    mock_generate.return_value = N(fields=[])

    service = AutoFillService()
    fields = [
        {
            "id": str(index),
            "label": f"Field {index}",
            "options": [],
        }
        for index in range(15)
    ]

    service.mapFieldsWithAI({"name": "Ada"}, fields)

    assert mock_generate.call_count == 1
    _, chunk = mock_generate.call_args[0]
    assert len(chunk) == 15