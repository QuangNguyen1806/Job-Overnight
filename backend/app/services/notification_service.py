
import os

from uuid import uuid4
from datetime import datetime, timedelta, timezone
from html import escape

from .email_service import EmailService


class NotificationService:

    DEFAULT_FREQUENCY = 7

    TERMINAL_STATUSES = {
        "rejected",
        "accepted",
        "withdrawn"
    }


    def __init__(
        self,
        repository,
        email_service=None
    ):

        self.repository = repository

        self.email_service = (
            email_service or EmailService(dry_run=True)
        )

        self.frontend_url = os.getenv(
            "FRONTEND_URL",
            "http://localhost:3000"
        ).rstrip("/")


    def getUser(self, user_id):

        user = self.repository.getUser(user_id)

        if user is None:
            raise ValueError("User not found.")

        return user


    def getApplication(self, user_id, application_id):

        application = self.repository.getApplication(
            application_id
        )

        if (
            application is None
            or application["user_id"] != user_id
        ):
            raise ValueError("Application not found.")

        return application


    def validateFrequency(self, frequency):

        if (
            not isinstance(frequency, int)
            or isinstance(frequency, bool)
            or frequency <= 0
        ):
            raise ValueError(
                "Frequency must be a positive integer."
            )


    # ==========================================
    # SCHEDULE CHECK-IN
    # ==========================================

    def scheduleCheckin(
        self,
        user_id,
        application_id=None,
        frequency=None
    ):

        user = self.getUser(user_id)

        if application_id is not None:

            application = self.getApplication(
                user_id,
                application_id
            )

            if application["status"].lower() in (
                self.TERMINAL_STATUSES
            ):
                return None

        if frequency is None:

            frequency = user.get(
                "checkin_frequency_in_days",
                self.DEFAULT_FREQUENCY
            )

        self.validateFrequency(frequency)

        # Prevent duplicate active check-ins
        for existing in self.repository.getUserCheckins(
            user_id
        ):

            if (
                existing["application_id"] == application_id

                and existing["completion_status"]
                in ("pending", "sent")
            ):

                return existing

        checkin = {
            "check_in_id": uuid4(),

            "user_id": user_id,

            "application_id": application_id,

            "due_date": (
                datetime.now(timezone.utc)
                + timedelta(days=frequency)
            ),

            "completion_status": "pending",

            "user_feedback": None,

            "frequency_in_days": frequency
        }

        self.repository.saveCheckin(checkin)

        print(
            f"Check-in scheduled for "
            f"{checkin['due_date']}"
        )

        return checkin


    # ==========================================
    # SEND CHECK-IN EMAIL
    # ==========================================

    def sendCheckinEmail(
        self,
        user_id,
        checkin_id
    ):

        user = self.getUser(user_id)

        checkin = self.repository.getCheckin(
            checkin_id
        )

        if (
            checkin is None
            or checkin["user_id"] != user_id
        ):
            raise ValueError("Check-in not found.")

        if checkin["completion_status"] != "pending":
            return False

        if checkin["due_date"] > datetime.now(timezone.utc):
            return False

        application_name = "your job search"

        if checkin["application_id"] is not None:

            application = self.getApplication(
                user_id,
                checkin["application_id"]
            )

            if application["status"].lower() in (
                self.TERMINAL_STATUSES
            ):
                return False

            application_name = (
                f"{application['job_title']} at "
                f"{application['company']}"
            )

        feedback_url = (
            f"{self.frontend_url}/check-ins/"
            f"{checkin_id}"
        )

        html = f"""
        <h2>Job-Overnight Check-In</h2>

        <p>Hello {escape(user['name'])},</p>

        <p>Have you received any updates regarding
        {escape(application_name)}?</p>

        <p>Please update your application progress.</p>

        <p>
            <a href="{escape(feedback_url, quote=True)}">
                Provide an update
            </a>
        </p>

        <p>Job-Overnight Team</p>
        """

        try:

            self.email_service.sendEmail(
                recipient=user["email"],
                subject="Job-Overnight: Application Check-In",
                html=html
            )

        except Exception:

            checkin["completion_status"] = "failed"

            self.repository.saveCheckin(checkin)

            raise

        checkin["completion_status"] = "sent"

        self.repository.saveCheckin(checkin)

        return True


    # ==========================================
    # RECORD FEEDBACK
    # ==========================================

    def recordFeedback(
        self,
        user_id,
        checkin_id,
        feedback
    ):

        checkin = self.repository.getCheckin(
            checkin_id
        )

        if (
            checkin is None
            or checkin["user_id"] != user_id
        ):
            raise ValueError("Check-in not found.")

        if checkin["completion_status"] != "sent":
            raise ValueError(
                "Check-in is not awaiting feedback."
            )

        if not isinstance(feedback, str) or not feedback.strip():
            raise ValueError("Feedback cannot be empty.")

        checkin["user_feedback"] = feedback.strip()

        checkin["completion_status"] = "completed"

        self.repository.saveCheckin(checkin)

        print("Feedback successfully recorded.")

        # Schedule the next check-in
        next_checkin = self.scheduleCheckin(
            user_id=user_id,

            application_id=checkin["application_id"],

            frequency=checkin["frequency_in_days"]
        )

        return {
            "completed_checkin": checkin,
            "next_checkin": next_checkin
        }


    # ==========================================
    # UPDATE FREQUENCY
    # ==========================================

    def updateCheckinFrequency(
        self,
        user_id,
        frequency
    ):

        self.validateFrequency(frequency)

        user = self.getUser(user_id)

        user["checkin_frequency_in_days"] = frequency

        self.repository.addUser(user)

        updated = 0

        for checkin in self.repository.getUserCheckins(
            user_id
        ):

            if checkin["completion_status"] in (
                "pending",
                "sent"
            ):

                checkin["frequency_in_days"] = frequency

                if checkin["completion_status"] == "pending":

                    checkin["due_date"] = (
                        datetime.now(timezone.utc)
                        + timedelta(days=frequency)
                    )

                self.repository.saveCheckin(checkin)

                updated += 1

        return {
            "frequency_in_days": frequency,
            "updated_checkins": updated
        }


    # ==========================================
    # SEND STATUS UPDATE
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

        html = f"""
        <h2>Application Status Update</h2>

        <p>Hello {escape(user['name'])},</p>

        <p>Your application for
        {escape(application['job_title'])}
        at {escape(application['company'])}
        has been updated.</p>

        <p>
            Current status:
            <strong>
                {escape(application['status'])}
            </strong>
        </p>

        <p>Log in to Job-Overnight for more details.</p>
        """

        return self.email_service.sendEmail(
            recipient=user["email"],
            subject="Job Application Status Update",
            html=html
        )


    # ==========================================
    # PROCESS DUE CHECK-INS
    # ==========================================

    def processDueCheckins(self):

        due_checkins = self.repository.getDueCheckins(
            datetime.now(timezone.utc)
        )

        results = {
            "processed": 0,
            "sent": 0,
            "failed": 0,
            "skipped": 0
        }

        for checkin in due_checkins:

            results["processed"] += 1

            try:

                sent = self.sendCheckinEmail(
                    user_id=checkin["user_id"],
                    checkin_id=checkin["check_in_id"]
                )

                if sent:
                    results["sent"] += 1

                else:
                    results["skipped"] += 1

            except Exception as error:

                results["failed"] += 1

                print(f"Email failed: {type(error).__name__}")

        return results
