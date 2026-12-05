
import os
from html import escape

import resend
from dotenv import load_dotenv

load_dotenv()


class EmailService:

    def __init__(self, dry_run=True):

        self.dry_run = dry_run

        self.sender = os.getenv(
            "NOTIFICATION_EMAIL",
            "onboarding@resend.dev"
        )

        if not self.dry_run:

            resend.api_key = os.getenv("RESEND_API_KEY")

            if not resend.api_key:
                raise ValueError("RESEND_API_KEY is missing.")

            # 3 seconds to connect plus 7 to answer, so a send stops after about 10 (REQ 7, 7.5).
            resend.default_http_client = resend.RequestsClient(timeout=(3, 7))

    def sendEmail(self, recipient, subject, html, idempotency_key=None):

        if self.dry_run:

            print("\n========== EMAIL SIMULATION ==========")
            print(f"From: {self.sender}")
            print(f"To: {recipient}")
            print(f"Subject: {subject}")
            print(f"Body:\n{html}")
            print("======================================\n")

            return {"status": "simulated"}

        response = resend.Emails.send({
            "from": self.sender,
            "to": [recipient],
            "subject": subject,
            "html": html
        }, {"idempotency_key": idempotency_key} if idempotency_key else None)

        return response

    def sendPlainTextEmail(self, to, subject, body, idempotency_key=None):

        html = escape(body).replace("\n", "<br>")

        return self.sendEmail(
            recipient=to,
            subject=subject,
            html=html,
            idempotency_key=idempotency_key
        )
