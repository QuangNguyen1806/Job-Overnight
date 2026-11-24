import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.orm import Session

from app.database import engine
from app.models import CheckIn, User
from app.services.notification_service import NotificationService


@pytest.fixture
def db():
    with engine.connect() as connection, connection.begin() as transaction:
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def user(db):
    user = User(name="Test User", email=f"{uuid.uuid4()}@example.com")
    db.add(user)
    db.flush()
    return user


@pytest.fixture
def sent():
    return []


@pytest.fixture
def service(db, sent):
    return NotificationService(db, lambda to, subject, body: sent.append(to))


def make_due(checkin):
    checkin.due_date = datetime.now(timezone.utc) - timedelta(minutes=1)


def test_schedule_uses_default_frequency(service, user):
    checkin = service.scheduleCheckin(user.user_id)
    assert checkin.frequency_in_days == 7
    assert checkin.completion_status == "pending"
    assert checkin.due_date > datetime.now(timezone.utc) + timedelta(days=6)


def test_schedule_does_not_duplicate_open_checkin(service, user):
    assert service.scheduleCheckin(user.user_id) is service.scheduleCheckin(user.user_id)


def test_email_not_sent_before_due(service, user, sent):
    service.scheduleCheckin(user.user_id)
    assert service.sendCheckinEmail(user.user_id) is None
    assert sent == []


def test_due_checkin_is_emailed(service, user, sent):
    make_due(service.scheduleCheckin(user.user_id))
    checkin = service.sendDueCheckins()[0]
    assert checkin.completion_status == "sent"
    assert sent == [user.email]


def test_failed_email_stays_on_record_and_is_retried(db, user, sent):
    def down(to, subject, body):
        raise ConnectionError("email service unavailable")

    make_due(NotificationService(db, down).scheduleCheckin(user.user_id))
    checkin = NotificationService(db, down).sendCheckinEmail(user.user_id)
    assert checkin.completion_status == "failed"

    retried = NotificationService(db, lambda to, subject, body: sent.append(to)).sendCheckinEmail(user.user_id)
    assert retried is checkin
    assert retried.completion_status == "sent"


def test_feedback_completes_checkin_and_schedules_next(service, user):
    first = service.updateCheckinFrequency(user.user_id, 14)
    make_due(first)
    service.sendCheckinEmail(user.user_id)

    following = service.recordFeedback(first.check_in_id, "Two interviews this week.")
    assert first.completion_status == "completed"
    assert first.user_feedback == "Two interviews this week."
    assert following.check_in_id != first.check_in_id
    assert following.frequency_in_days == 14


def test_feedback_rejected_for_unsent_checkin(service, user):
    checkin = service.scheduleCheckin(user.user_id)
    with pytest.raises(ValueError):
        service.recordFeedback(checkin.check_in_id, "too early")


def test_frequency_change_moves_due_date(service, user):
    checkin = service.scheduleCheckin(user.user_id)
    old_due = checkin.due_date
    service.updateCheckinFrequency(user.user_id, 3)
    assert checkin.frequency_in_days == 3
    assert checkin.due_date == old_due - timedelta(days=4)


@pytest.mark.parametrize("frequency", [0, -1])
def test_frequency_must_be_positive(service, user, frequency):
    with pytest.raises(ValueError):
        service.updateCheckinFrequency(user.user_id, frequency)
