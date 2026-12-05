import uuid
from datetime import datetime, timedelta, timezone

import pytest
import requests
import resend
from sqlalchemy import select

from app.database import SessionLocal
from app.models import CheckIn, User
from app.services import checkin_worker
from app.services.email_service import EmailService
from app.services.notification_service import NotificationService


@pytest.fixture
def sent():
    return []


@pytest.fixture
def service(db, sent):
    return NotificationService(db, lambda to, subject, body, key: sent.append(to))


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
    def down(to, subject, body, key):
        raise ConnectionError("email service unavailable")

    make_due(NotificationService(db, down).scheduleCheckin(user.user_id))
    checkin = NotificationService(db, down).sendCheckinEmail(user.user_id)
    assert checkin.completion_status == "failed"

    retried = NotificationService(db, lambda to, subject, body, key: sent.append(to)).sendCheckinEmail(user.user_id)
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


@pytest.mark.parametrize("frequency", [0, -1, 366, 10**9])
def test_frequency_must_be_1_to_365(service, user, frequency):
    with pytest.raises(ValueError):
        service.updateCheckinFrequency(user.user_id, frequency)


def test_retry_uses_the_same_key_and_links_to_the_checkin(db, user):
    calls = []

    def down(*args):
        calls.append(args)
        raise TimeoutError

    service = NotificationService(db, down)
    checkin = service.scheduleCheckin(user.user_id)
    make_due(checkin)
    service.sendDueCheckins()
    service.sendDueCheckins()
    assert [call[3] for call in calls] == [str(checkin.check_in_id)] * 2
    assert calls[0] == calls[1]
    assert f"/check-ins/{checkin.check_in_id}" in calls[0][2]


def test_sent_emails_stay_saved_if_the_run_crashes(db, user, sent):
    other = User(name="Other", email=f"{uuid.uuid4()}@example.com")
    db.add(other)
    db.flush()

    def crash_on_second(to, subject, body, key):
        if sent:
            raise KeyboardInterrupt
        sent.append(to)

    service = NotificationService(db, crash_on_second)
    for person in (user, other):
        make_due(service.scheduleCheckin(person.user_id))
    db.commit()
    with pytest.raises(KeyboardInterrupt):
        service.sendDueCheckins()
    db.rollback()
    statuses = [checkin.completion_status for checkin in db.scalars(select(CheckIn))]
    assert sorted(statuses) == ["pending", "sent"]


def test_run_once_survives_a_database_error(monkeypatch):
    def down():
        raise ConnectionError("database unavailable")

    monkeypatch.setattr(checkin_worker, "SessionLocal", down)
    checkin_worker.run_once(None)


def test_worker_skips_a_checkin_another_worker_is_sending(sent):
    with SessionLocal.begin() as db:
        person = User(name="Locked", email=f"{uuid.uuid4()}@example.com")
        db.add(person)
        db.flush()
        user_id = person.user_id
        make_due(NotificationService(db, None).scheduleCheckin(user_id))
    try:
        with SessionLocal() as first, SessionLocal() as second:
            NotificationService(first, None)._open_checkin(user_id, lock=True)
            fake = lambda to, subject, body, key: sent.append(to)
            assert NotificationService(second, fake).sendCheckinEmail(user_id) is None
            assert sent == []
    finally:
        with SessionLocal.begin() as db:
            db.delete(db.get(User, user_id))


def test_real_email_has_a_10_second_limit_and_a_key(monkeypatch):
    calls = []

    def fake_request(**kwargs):
        calls.append(kwargs)
        raise requests.Timeout

    monkeypatch.setenv("RESEND_API_KEY", "test")
    monkeypatch.setattr(requests, "request", fake_request)
    monkeypatch.setattr(resend, "default_http_client", resend.default_http_client)
    monkeypatch.setattr(resend, "api_key", None)
    with pytest.raises(Exception):
        EmailService(dry_run=False).sendPlainTextEmail("a@example.com", "Hi", "<b>", "key-1")
    assert sum(calls[0]["timeout"]) == 10
    assert calls[0]["headers"]["Idempotency-Key"] == "key-1"
    assert calls[0]["json"]["html"] == "&lt;b&gt;"


def test_real_email_needs_an_api_key(monkeypatch):
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.setattr(resend, "api_key", None)
    with pytest.raises(ValueError):
        EmailService(dry_run=False)
