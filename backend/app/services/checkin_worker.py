
from app.database import SessionLocal

from .notification_service import NotificationService


def process_checkins():

    with SessionLocal() as db:

        service = NotificationService(db)

        results = service.processDueCheckins()

        print(results)


if __name__ == "__main__":

    process_checkins()
