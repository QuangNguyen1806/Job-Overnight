
from uuid import uuid4
from datetime import datetime, timedelta, timezone
from pprint import pprint

from .notification_service import NotificationService
from .notification_repository import (
    InMemoryNotificationRepository
)
from .email_service import EmailService


if __name__ == "__main__":

    repository = InMemoryNotificationRepository()

    email_service = EmailService(
        dry_run=False
    )

    service = NotificationService(
        repository=repository,
        email_service=email_service
    )

    user_id = uuid4()
    application_id = uuid4()

    email = input("Enter your email address: ").strip()

    # ==========================================
    # CREATE MOCK USER
    # ==========================================

    repository.addUser({
        "user_id": user_id,
        "name": "Test User",
        "email": email,
        "checkin_frequency_in_days": 7
    })

    # ==========================================
    # CREATE MOCK APPLICATION
    # ==========================================

    repository.addApplication({
        "application_id": application_id,
        "user_id": user_id,
        "company": "Example Company",
        "job_title": "Software Engineer",
        "status": "submitted"
    })

    # ==========================================
    # TEST 1: SCHEDULE CHECK-IN
    # ==========================================

    print("\nTEST 1: Schedule check-in")

    checkin = service.scheduleCheckin(
        user_id=user_id,
        application_id=application_id
    )

    pprint(checkin)

    assert checkin["completion_status"] == "pending"

    # ==========================================
    # TEST 2: PREVENT EARLY EMAIL
    # ==========================================

    print("\nTEST 2: Check-in is not due yet")

    results = service.processDueCheckins()

    pprint(results)

    assert results["processed"] == 0

    # ==========================================
    # TEST 3: SIMULATE DUE CHECK-IN
    # ==========================================

    print("\nTEST 3: Simulate due check-in")

    checkin["due_date"] = (
        datetime.now(timezone.utc)
        - timedelta(minutes=1)
    )

    repository.saveCheckin(checkin)

    results = service.processDueCheckins()

    pprint(results)

    assert results["sent"] == 1

    assert checkin["completion_status"] == "sent"

    # ==========================================
    # TEST 4: PREVENT DUPLICATE EMAIL
    # ==========================================

    print("\nTEST 4: Prevent duplicate email")

    results = service.processDueCheckins()

    pprint(results)

    assert results["processed"] == 0

    # ==========================================
    # TEST 5: RECORD FEEDBACK
    # ==========================================

    print("\nTEST 5: Record feedback")

    results = service.recordFeedback(
        user_id=user_id,
        checkin_id=checkin["check_in_id"],
        feedback="No response from the company yet."
    )

    pprint(results)

    assert checkin["completion_status"] == "completed"

    assert results["next_checkin"] is not None

    assert (
        results["next_checkin"]["completion_status"]
        == "pending"
    )

    # ==========================================
    # TEST 6: UPDATE FREQUENCY
    # ==========================================

    print("\nTEST 6: Update check-in frequency")

    results = service.updateCheckinFrequency(
        user_id=user_id,
        frequency=14
    )

    pprint(results)

    assert results["frequency_in_days"] == 14

    # ==========================================
    # TEST 7: SEND STATUS UPDATE
    # ==========================================

    print("\nTEST 7: Send status update")

    application = repository.getApplication(
        application_id
    )

    application["status"] = "interview_scheduled"

    repository.addApplication(application)

    service.sendStatusUpdate(
        user_id=user_id,
        application_id=application_id
    )

    # ==========================================
    # DISPLAY FINAL STATE
    # ==========================================

    print("\nFINAL CHECK-IN RECORDS")

    pprint(
        repository.getUserCheckins(user_id)
    )

    print("\nAll tests passed successfully.")
