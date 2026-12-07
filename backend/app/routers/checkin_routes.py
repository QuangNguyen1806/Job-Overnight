import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, CheckIn

from app.routers.integration_auth import (
    current_user_id,
    require_owner
)
from app.services.notification_service import NotificationService

# shortcut: routes trust the user_id in the URL, add a login check once the Authentication API is chosen.
router = APIRouter(tags=["check-ins"])


class FrequencyIn(BaseModel):
    frequency_in_days: int


class FeedbackIn(BaseModel):
    feedback: str = Field(min_length=1, max_length=5000)


class CheckInOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    check_in_id: uuid.UUID
    due_date: datetime
    completion_status: str
    frequency_in_days: int
    user_feedback: str | None


def no_email_provider(to, subject, body, idempotency_key):
    raise RuntimeError("Email is sent by checkin_worker")


def get_service(db: Session = Depends(get_db)):
    # These routes never send email; checkin_worker does.
    return NotificationService(db, no_email_provider)


@router.post(
    "/users/{user_id}/checkins",
    response_model=CheckInOut
)
def schedule_checkin(
    user_id: uuid.UUID,
    service: NotificationService = Depends(get_service),
    authenticated_user_id: uuid.UUID = Depends(current_user_id)
):
    require_owner(user_id, authenticated_user_id)

    if service.db.get(User, user_id) is None:
        raise HTTPException(404, "user not found")

    return service.scheduleCheckin(user_id)


@router.put(
    "/users/{user_id}/checkins/frequency",
    response_model=CheckInOut
)
def set_checkin_frequency(
    user_id: uuid.UUID,
    body: FrequencyIn,
    service: NotificationService = Depends(get_service),
    authenticated_user_id: uuid.UUID = Depends(current_user_id)
):
    require_owner(user_id, authenticated_user_id)

    if service.db.get(User, user_id) is None:
        raise HTTPException(404, "user not found")

    try:
        return service.updateCheckinFrequency(
            user_id,
            body.frequency_in_days
        )
    except ValueError as error:
        raise HTTPException(400, str(error))


@router.post(
    "/checkins/{check_in_id}/feedback",
    response_model=CheckInOut
)
def submit_checkin_feedback(
    check_in_id: uuid.UUID,
    body: FeedbackIn,
    service: NotificationService = Depends(get_service),
    authenticated_user_id: uuid.UUID = Depends(current_user_id)
):
    checkin = service.db.get(CheckIn, check_in_id)

    if checkin is None:
        raise HTTPException(404, "Resource not found")

    require_owner(
        checkin.user_id,
        authenticated_user_id
    )

    try:
        return service.recordFeedback(
            check_in_id,
            body.feedback
        )
    except LookupError as error:
        raise HTTPException(404, str(error))
    except ValueError as error:
        raise HTTPException(409, str(error))

@router.get(
    "/users/{user_id}/checkins",
    response_model=list[CheckInOut]
)
def get_checkins(
    user_id: uuid.UUID,
    service: NotificationService = Depends(get_service),
    authenticated_user_id: uuid.UUID = Depends(current_user_id)
):
    require_owner(user_id, authenticated_user_id)

    if service.db.get(User, user_id) is None:
        raise HTTPException(404, "user not found")

    checkins = service.db.scalars(
        select(CheckIn)
        .where(CheckIn.user_id == user_id)
        .order_by(CheckIn.due_date.desc())
    ).all()

    return list(checkins)