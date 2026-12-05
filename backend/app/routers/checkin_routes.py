
import uuid
from app.routers.integration_auth import current_user_id, require_owner
import logging

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db

from app.models import CheckIn

from app.services.notification_service import (
    NotificationService
)

from app.schemas.checkin_schema import (
    ScheduleCheckInIn,
    FrequencyIn,
    FeedbackIn,
    CheckInOut,
    CheckInListOut
)


logger = logging.getLogger(__name__)


router = APIRouter(
    tags=["Check-ins"]
)


# ==========================================
# SERVICE DEPENDENCY
# ==========================================

def no_email_provider(to, subject, body):

    raise RuntimeError(
        "Email delivery must be handled by "
        "the check-in worker."
    )


def get_service(
    db: Session = Depends(get_db)
):

    return NotificationService(
        db=db,
        send_email=no_email_provider
    )


# ==========================================
# SCHEDULE A CHECK-IN
# ==========================================

@router.post(
    "/users/{user_id}/checkins",
    response_model=CheckInOut
)
def schedule_checkin(

    user_id: uuid.UUID,

    body: ScheduleCheckInIn,

    actor: uuid.UUID = Depends(current_user_id),
    service: NotificationService = Depends(
        get_service
    )

):

    require_owner(user_id, actor)
    try:

        checkin = service.scheduleCheckin(
            user_id=user_id,

            frequency_in_days=body.frequency_in_days
        )

        result = CheckInOut.model_validate(checkin)

        service.db.commit()

        return result

    except LookupError as error:

        service.db.rollback()

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:

        service.db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        service.db.rollback()

        logger.error("Unable to schedule check-in.")

        raise HTTPException(
            status_code=500,
            detail="Unable to schedule check-in."
        )


# ==========================================
# GET ALL CHECK-INS FOR A USER
# ==========================================

@router.get(
    "/users/{user_id}/checkins",
    response_model=CheckInListOut
)
def get_user_checkins(

    user_id: uuid.UUID,

    actor: uuid.UUID = Depends(current_user_id),
    service: NotificationService = Depends(
        get_service
    )

):

    require_owner(user_id, actor)
    try:

        service.getUser(user_id)

        checkins = service.db.scalars(

            select(CheckIn)

            .where(
                CheckIn.user_id == user_id
            )

            .order_by(
                CheckIn.due_date.desc()
            )

        ).all()

        return CheckInListOut(
            user_id=user_id,

            total=len(checkins),

            check_ins=[
                CheckInOut.model_validate(checkin)
                for checkin in checkins
            ]
        )

    except LookupError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


# ==========================================
# GET AN INDIVIDUAL CHECK-IN
# ==========================================

@router.get(
    "/checkins/{check_in_id}",
    response_model=CheckInOut
)
def get_checkin(

    check_in_id: uuid.UUID,

    actor: uuid.UUID = Depends(current_user_id),
    service: NotificationService = Depends(
        get_service
    )

):

    checkin = service.db.get(
        CheckIn,
        check_in_id
    )

    if checkin is None or checkin.user_id != actor:

        raise HTTPException(
            status_code=404,
            detail="Check-in not found."
        )

    return checkin


# ==========================================
# UPDATE CHECK-IN FREQUENCY
# ==========================================

@router.put(
    "/users/{user_id}/checkins/frequency",
    response_model=CheckInOut
)
def set_checkin_frequency(

    user_id: uuid.UUID,

    body: FrequencyIn,

    actor: uuid.UUID = Depends(current_user_id),
    service: NotificationService = Depends(
        get_service
    )

):

    require_owner(user_id, actor)
    try:

        checkin = service.updateCheckinFrequency(
            user_id=user_id,

            frequency=body.frequency_in_days
        )

        result = CheckInOut.model_validate(checkin)

        service.db.commit()

        return result

    except LookupError as error:

        service.db.rollback()

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:

        service.db.rollback()

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        service.db.rollback()

        logger.error(
            "Unable to update check-in frequency."
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to update check-in frequency."
        )


# ==========================================
# SUBMIT CHECK-IN FEEDBACK
# ==========================================

@router.post(
    "/checkins/{check_in_id}/feedback",
    response_model=CheckInOut
)
def submit_checkin_feedback(

    check_in_id: uuid.UUID,

    body: FeedbackIn,

    actor: uuid.UUID = Depends(current_user_id),
    service: NotificationService = Depends(
        get_service
    )

):

    checkin = service.db.get(CheckIn, check_in_id)
    if checkin is None or checkin.user_id != actor:
        raise HTTPException(404, "Check-in not found.")
    try:

        next_checkin = service.recordFeedback(
            checkin_id=check_in_id,

            feedback=body.feedback
        )

        result = CheckInOut.model_validate(
            next_checkin
        )

        service.db.commit()

        return result

    except LookupError as error:

        service.db.rollback()

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:

        service.db.rollback()

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except Exception:

        service.db.rollback()

        logger.error(
            "Unable to record check-in feedback."
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to record check-in feedback."
        )
