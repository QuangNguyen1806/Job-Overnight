import logging
import time

from app.database import SessionLocal
from app.services.email_service import EmailService
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

# Every 30 minutes, so due check-ins are checked at least once an hour (REQ 7, 7.4).
INTERVAL_SECONDS = 30 * 60


def run_once(send_email):
    try:
        with SessionLocal() as db:
            checkins = NotificationService(db, send_email).sendDueCheckins()
        logger.info("%d due check-ins processed", len(checkins))
    except Exception:
        # One failed run, such as a database restart, must not stop the timer.
        logger.exception("check-in run failed")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    send_email = EmailService(dry_run=False).sendPlainTextEmail
    while True:
        run_once(send_email)
        time.sleep(INTERVAL_SECONDS)
