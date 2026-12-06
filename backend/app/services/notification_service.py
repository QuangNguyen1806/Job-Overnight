import logging
import os
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CheckIn, User, JobApplication

logger = logging.getLogger(__name__)

CHECKIN_SUBJECT = "Job Overnight check-in"
CHECKIN_BODY = (
    "Hi {name},\n\n"
    "How is your job search going? Let us know about any interviews or job offers "
    "since your last check-in, and how useful Job Overnight has been for you.\n\n"
    "Answer here: {feedback_url}"
)


class NotificationService:
    # send_email(to, subject, body, idempotency_key) raises on failure.
    def __init__(self, db: Session, send_email: Callable[[str, str, str, str], object]):
        self.db = db
        self.send_email = send_email
        self.frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000").rstrip("/")

    def _open_checkin(self, user_id, lock=False):
        query = (
            select(CheckIn)
            .where(CheckIn.user_id == user_id, CheckIn.completion_status.in_(["pending", "failed"]))
            .order_by(CheckIn.due_date)
            .limit(1)
        )
        if lock:
            # Skips a check-in another worker is already sending.
            query = query.with_for_update(skip_locked=True)
        return self.db.scalars(query).first()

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
        checkin = self._open_checkin(user_id, lock=True)
        if checkin is None or checkin.due_date > datetime.now(timezone.utc):
            return None
        user = self.db.get(User, user_id)
        try:
            body = CHECKIN_BODY.format(name=user.name, feedback_url=f"{self.frontend_url}/check-ins/{checkin.check_in_id}")
            # The same key on a retry stops a second email if the first one got through after a timeout.
            self.send_email(user.email, CHECKIN_SUBJECT, body, str(checkin.check_in_id))
            checkin.completion_status = "sent"
        except Exception as error:
            logger.error("check-in %s email failed: %s", checkin.check_in_id, type(error).__name__)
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
        checkins = []
        for user_id in due_users:
            checkins.append(self.sendCheckinEmail(user_id))
            # Saved after each email, so a crash partway through does not email everyone again.
            self.db.commit()
        return checkins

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
        if not 1 <= frequency <= 365:
            raise ValueError("frequency must be between 1 and 365 days")
        checkin = self.scheduleCheckin(user_id, frequency)
        checkin.due_date += timedelta(days=frequency - checkin.frequency_in_days)
        checkin.frequency_in_days = frequency
        self.db.flush()
        return checkin

    def sendAutoFillNotification(self, user_id, application_id):
        pass

    def sendStatusUpdate(self, user_id, application_id):
        pass

    def scheduleAfterSubmission(self, user_id, application_id):

        # Serialize submission-triggered scheduling for this user.
        user = self.db.scalar(
            select(User)
            .where(User.user_id == user_id)
            .with_for_update()
        )

        if user is None:
            raise LookupError("User not found.")

        application = self.db.scalar(
            select(JobApplication).where(
                JobApplication.application_id == application_id,
                JobApplication.user_id == user_id
            )
        )

        if application is None:
            raise LookupError("Application not found.")

        if application.submission_status != "submitted":
            raise ValueError("Application has not been submitted.")

        # Reuse an existing outstanding user-level check-in.
        existing = self.db.scalar(
            select(CheckIn)
            .where(
                CheckIn.user_id == user_id,
                CheckIn.application_id.is_(None),
                CheckIn.completion_status.in_(
                    ["pending", "failed", "sent"]
                )
            )
            .order_by(CheckIn.due_date)
            .limit(1)
        )

        if existing is not None:
            return existing

        return self.scheduleCheckin(user_id)
