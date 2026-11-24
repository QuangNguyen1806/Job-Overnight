from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CheckIn, User

CHECKIN_SUBJECT = "Job Overnight check-in"
CHECKIN_BODY = (
    "Hi {name},\n\n"
    "How is your job search going? Let us know about any interviews or job offers "
    "since your last check-in, and how useful Job Overnight has been for you."
)


class NotificationService:
    # send_email(to, subject, body) raises on failure; the Email Service provider is not chosen yet.
    def __init__(self, db: Session, send_email: Callable[[str, str, str], None]):
        self.db = db
        self.send_email = send_email

    def _open_checkin(self, user_id):
        return self.db.scalars(
            select(CheckIn)
            .where(CheckIn.user_id == user_id, CheckIn.completion_status.in_(["pending", "failed"]))
            .order_by(CheckIn.due_date)
        ).first()

    def scheduleCheckin(self, user_id, frequency_in_days=None):
        if open_checkin := self._open_checkin(user_id):
            return open_checkin
        if frequency_in_days is None:
            last = self.db.scalars(
                select(CheckIn).where(CheckIn.user_id == user_id).order_by(CheckIn.due_date.desc())
            ).first()
            frequency_in_days = last.frequency_in_days if last else 7
        checkin = CheckIn(
            user_id=user_id,
            frequency_in_days=frequency_in_days,
            due_date=datetime.now(timezone.utc) + timedelta(days=frequency_in_days),
        )
        self.db.add(checkin)
        self.db.flush()
        return checkin

    def sendCheckinEmail(self, user_id):
        checkin = self._open_checkin(user_id)
        if checkin is None or checkin.due_date > datetime.now(timezone.utc):
            return None
        user = self.db.get(User, user_id)
        try:
            self.send_email(user.email, CHECKIN_SUBJECT, CHECKIN_BODY.format(name=user.name))
            checkin.completion_status = "sent"
        except Exception:
            # A failed email stays on record and is retried on the next run, so the schedule is not lost.
            checkin.completion_status = "failed"
        self.db.flush()
        return checkin

    def sendDueCheckins(self):
        due_users = self.db.scalars(
            select(CheckIn.user_id)
            .where(
                CheckIn.completion_status.in_(["pending", "failed"]),
                CheckIn.due_date <= datetime.now(timezone.utc),
            )
            .distinct()
        ).all()
        return [self.sendCheckinEmail(user_id) for user_id in due_users]

    def recordFeedback(self, checkin_id, feedback):
        checkin = self.db.get(CheckIn, checkin_id)
        if checkin is None:
            raise LookupError("check-in not found")
        if checkin.completion_status != "sent":
            raise ValueError("feedback can only be recorded for a check-in that was sent")
        checkin.user_feedback = feedback
        checkin.completion_status = "completed"
        self.db.flush()
        return self.scheduleCheckin(checkin.user_id, checkin.frequency_in_days)

    def updateCheckinFrequency(self, user_id, frequency):
        if frequency <= 0:
            raise ValueError("frequency must be a positive number of days")
        checkin = self.scheduleCheckin(user_id, frequency)
        checkin.due_date += timedelta(days=frequency - checkin.frequency_in_days)
        checkin.frequency_in_days = frequency
        self.db.flush()
        return checkin

    def sendAutoFillNotification(self, user_id, application_id):
        pass

    def sendStatusUpdate(self, user_id, application_id):
        pass
