import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app
from app.services.notification_service import NotificationService
from app.routers.integration_auth import current_user_id

@pytest.fixture
def client(db, user):
    app.dependency_overrides[get_db] = lambda: db

    app.dependency_overrides[current_user_id] = (
        lambda: user.user_id
    )

    yield TestClient(app)

    app.dependency_overrides.clear()


def sent_checkin(db, user):
    service = NotificationService(db, lambda to, subject, body, key: None)
    checkin = service.scheduleCheckin(user.user_id)
    checkin.due_date = datetime.now(timezone.utc) - timedelta(minutes=1)
    return service.sendCheckinEmail(user.user_id)


def test_user_sets_frequency(client, user):
    response = client.put(f"/users/{user.user_id}/checkins/frequency", json={"frequency_in_days": 14})
    assert response.status_code == 200
    assert response.json()["frequency_in_days"] == 14
    assert response.json()["completion_status"] == "pending"


def test_user_changes_frequency_without_duplicate_checkin(client, user):
    first = client.put(f"/users/{user.user_id}/checkins/frequency", json={"frequency_in_days": 14}).json()
    second = client.put(f"/users/{user.user_id}/checkins/frequency", json={"frequency_in_days": 3}).json()
    assert second["check_in_id"] == first["check_in_id"]
    assert second["frequency_in_days"] == 3


@pytest.mark.parametrize("frequency", [0, -2, 366, 10**9])
def test_frequency_must_be_1_to_365(client, user, frequency):
    response = client.put(f"/users/{user.user_id}/checkins/frequency", json={"frequency_in_days": frequency})
    assert response.status_code == 400


def test_frequency_for_unknown_user(client):
    response = client.put(f"/users/{uuid.uuid4()}/checkins/frequency", json={"frequency_in_days": 7})
    assert response.status_code == 404


def test_user_submits_feedback_and_next_checkin_is_scheduled(client, db, user):
    checkin = sent_checkin(db, user)
    response = client.post(f"/checkins/{checkin.check_in_id}/feedback", json={"feedback": "One interview."})
    assert response.status_code == 200
    assert response.json()["check_in_id"] != str(checkin.check_in_id)
    assert checkin.completion_status == "completed"
    assert checkin.user_feedback == "One interview."


def test_feedback_rejected_before_checkin_is_sent(client, db, user):
    checkin = NotificationService(db, None).scheduleCheckin(user.user_id)
    response = client.post(f"/checkins/{checkin.check_in_id}/feedback", json={"feedback": "too early"})
    assert response.status_code == 409


def test_feedback_for_unknown_checkin(client):
    response = client.post(f"/checkins/{uuid.uuid4()}/feedback", json={"feedback": "hello"})
    assert response.status_code == 404


def test_empty_feedback_is_rejected(client, db, user):
    checkin = sent_checkin(db, user)
    response = client.post(f"/checkins/{checkin.check_in_id}/feedback", json={"feedback": ""})
    assert response.status_code == 422


def test_first_checkin_uses_the_default_frequency(client, user):
    response = client.post(f"/users/{user.user_id}/checkins")
    assert response.status_code == 200
    assert response.json()["frequency_in_days"] == 7


def test_first_checkin_for_unknown_user(client):
    assert client.post(f"/users/{uuid.uuid4()}/checkins").status_code == 404
