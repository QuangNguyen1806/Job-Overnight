
import os
import logging

from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CheckIn, User, JobApplication


logger = logging.getLogger(__name__)


CHECKIN_SUBJECT = "Job Overnight check-in"

CHECKIN_BODY = (
    "Hi {name},\n\n"
    "How is your job search going?\n\n"
    "Let us know about any interviews or job offers "
    "since your last check-in, and how useful "
    "Job Overnight has been for you.\n\n"
    "Provide your feedback here:\n"
    "{feedback_url}\n\n"
    "Job Overnight Team"
)


class NotificationService:

    DEFAULT_FREQUENCY = 7

    def __init__(
        self,
        db: Session,
        send_email: Callable[[str, str, str], object]
    ):

        self.db = db
        self.send_email = send_email

        self.frontend_url = os.getenv(
            "FRONTEND_URL",
            "http://localhost:3000"
        ).rstrip("/")


    # ==========================================
    # GET USER
    # ==========================================

    def getUser(self, user_id):

        user = self.db.get(User, user_id)

        if user is None:
            raise LookupError("User not found.")

        return user


    # ==========================================
    # GET APPLICATION
    # ==========================================

    def getApplication(self, user_id, application_id):

        application = self.db.get(
            JobApplication,
            application_id
        )

        if (
            application is None
            or application.user_id != user_id
        ):
            raise LookupError("Application not found.")

        return application


    # ==========================================
    # VALIDATE FREQUENCY
    # ==========================================

    def _validate_frequency(self, frequency):

        if (
            not isinstance(frequency, int)
            or isinstance(frequency, bool)
            or not 1 <= frequency <= 365
        ):
            raise ValueError(
                "Frequency must be between 1 and 365 days."
            )


    # ==========================================
    # FIND OPEN CHECK-IN
    # ==========================================

    def _open_checkin(self, user_id, statuses=None):

        if statuses is None:

            statuses = [
                "pending",
                "failed",
                "sent"
            ]

        return self.db.scalars(
            select(CheckIn)
            .where(
                CheckIn.user_id == user_id,
                CheckIn.completion_status.in_(statuses)
            )
            .order_by(CheckIn.due_date)
        ).first()


    # ==========================================
    # SCHEDULE CHECK-IN
    # ==========================================

    def scheduleCheckin(
        self,
        user_id,
        frequency_in_days=None
    ):

        self.getUser(user_id)

        if frequency_in_days is not None:

            self._validate_frequency(
                frequency_in_days
            )

        # Prevent duplicate active check-ins.
        if open_checkin := self._open_checkin(user_id):

            return open_checkin

        # Retrieve the user's previous frequency.
        if frequency_in_days is None:

            last = self.db.scalars(
                select(CheckIn)
                .where(CheckIn.user_id == user_id)
                .order_by(CheckIn.due_date.desc())
            ).first()

            frequency_in_days = (
                last.frequency_in_days
                if last
                else self.DEFAULT_FREQUENCY
            )

        self._validate_frequency(
            frequency_in_days
        )

        checkin = CheckIn(
            user_id=user_id,

            frequency_in_days=frequency_in_days,

            completion_status="pending",

            due_date=(
                datetime.now(timezone.utc)
                + timedelta(days=frequency_in_days)
            )
        )

        self.db.add(checkin)
        self.db.flush()

        logger.info(
            "Check-in scheduled for user %s on %s",
            user_id,
            checkin.due_date
        )

        return checkin


    # ==========================================
    # SEND CHECK-IN EMAIL
    # ==========================================

    def sendCheckinEmail(self, user_id):

        checkin = self._open_checkin(
            user_id,
            statuses=["pending", "failed"]
        )

        if checkin is None:
            return None

        # Some database engines return naive datetimes.
        due_date = checkin.due_date

        if due_date.tzinfo is None:
            due_date = due_date.replace(
                tzinfo=timezone.utc
            )

        # Do not send emails before their due date.
        if due_date > datetime.now(timezone.utc):
            return None

        user = self.getUser(user_id)

        feedback_url = (
            f"{self.frontend_url}/check-ins/"
            f"{checkin.check_in_id}"
        )

        body = CHECKIN_BODY.format(
            name=user.name,
            feedback_url=feedback_url
        )

        try:

            self.send_email(
                user.email,
                CHECKIN_SUBJECT,
                body
            )

            checkin.completion_status = "sent"

            logger.info(
                "Check-in email accepted for user %s",
                user_id
            )

        except Exception as error:

            # Failed emails remain eligible for retry.
            checkin.completion_status = "failed"

            logger.error(
                "Check-in email failed for user %s: %s",
                user_id,
                type(error).__name__
            )

        self.db.flush()

        return checkin


    # ==========================================
    # PROCESS DUE CHECK-INS
    # ==========================================

    def sendDueCheckins(self):

        due_users = self.db.scalars(
            select(CheckIn.user_id)
            .where(
                CheckIn.completion_status.in_(
                    ["pending", "failed"]
                ),

                CheckIn.due_date
                <= datetime.now(timezone.utc)
            )
            .distinct()
        ).all()

        return [
            self.sendCheckinEmail(user_id)
            for user_id in due_users
        ]


    # ==========================================
    # RECORD FEEDBACK
    # ==========================================

    def recordFeedback(self, checkin_id, feedback):

        checkin = self.db.get(
            CheckIn,
            checkin_id
        )

        if checkin is None:

            raise LookupError(
                "Check-in not found."
            )

        if checkin.completion_status != "sent":

            raise ValueError(
                "Feedback can only be recorded for "
                "a check-in that was sent."
            )

        if (
            not isinstance(feedback, str)
            or not feedback.strip()
        ):

            raise ValueError(
                "Feedback cannot be empty."
            )

        if len(feedback.strip()) > 5000:

            raise ValueError(
                "Feedback cannot exceed 5000 characters."
            )

        checkin.user_feedback = feedback.strip()

        checkin.completion_status = "completed"

        self.db.flush()

        logger.info(
            "Feedback recorded for check-in %s",
            checkin_id
        )

        # Schedule the next check-in.
        # Return the next check-in to preserve
        # the existing frontend API contract.
        return self.scheduleCheckin(
            checkin.user_id,
            checkin.frequency_in_days
        )


    # ==========================================
    # UPDATE CHECK-IN FREQUENCY
    # ==========================================

    def updateCheckinFrequency(
        self,
        user_id,
        frequency
    ):

        self._validate_frequency(frequency)

        checkin = self.scheduleCheckin(
            user_id,
            frequency
        )

        # Only adjust the due date for emails
        # that have not been successfully sent.
        if checkin.completion_status in (
            "pending",
            "failed"
        ):

            checkin.due_date += timedelta(
                days=(
                    frequency
                    - checkin.frequency_in_days
                )
            )

        checkin.frequency_in_days = frequency

        self.db.flush()

        logger.info(
            "Check-in frequency updated to %s days "
            "for user %s",
            frequency,
            user_id
        )

        return checkin


    # ==========================================
    # SEND AUTOFILL NOTIFICATION
    # ==========================================

    def sendAutoFillNotification(
        self,
        user_id,
        application_id
    ):
        """
        Autofill completion is communicated through
        the frontend using application status updates.

        No email is sent.

        Retained for compatibility with the original
        NotificationService interface.
        """

        return None


    # ==========================================
    # SEND APPLICATION STATUS UPDATE
    # ==========================================

    def sendStatusUpdate(
        self,
        user_id,
        application_id
    ):

        user = self.getUser(user_id)

        application = self.getApplication(
            user_id,
            application_id
        )

        status = application.status

        # Support SQLAlchemy enums and strings.
        if hasattr(status, "value"):

            status = status.value

        formatted_status = (
            str(status)
            .replace("_", " ")
            .title()
        )

        subject = (
            "Job-Overnight: Application Status Update"
        )

        body = (
            f"Hi {user.name},\n\n"

            f"Your application for "
            f"{application.job_title} at "
            f"{application.company} has been updated.\n\n"

            f"Current status: {formatted_status}\n\n"

            f"Log in to Job-Overnight for more details:\n"
            f"{self.frontend_url}\n\n"

            "Job Overnight Team"
        )

        try:

            response = self.send_email(
                user.email,
                subject,
                body
            )

            logger.info(
                "Status update email accepted "
                "for application %s",
                application_id
            )

            return response

        except Exception as error:

            logger.error(
                "Status update email failed "
                "for application %s: %s",
                application_id,
                type(error).__name__
            )

            raise
