
import uuid

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# ==========================================
# REQUEST SCHEMAS
# ==========================================

class ScheduleCheckInIn(BaseModel):

    frequency_in_days: int | None = Field(
        default=None,
        ge=1,
        le=365,
        strict=True
    )


class FrequencyIn(BaseModel):

    frequency_in_days: int = Field(
        ge=1,
        le=365,
        strict=True
    )


class FeedbackIn(BaseModel):

    feedback: str = Field(
        min_length=1,
        max_length=5000
    )


# ==========================================
# RESPONSE SCHEMAS
# ==========================================

class CheckInOut(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    check_in_id: uuid.UUID

    due_date: datetime

    completion_status: Literal[
        "pending",
        "sent",
        "completed",
        "failed"
    ]

    frequency_in_days: int

    user_feedback: str | None


class CheckInListOut(BaseModel):

    user_id: uuid.UUID

    total: int

    check_ins: list[CheckInOut]
