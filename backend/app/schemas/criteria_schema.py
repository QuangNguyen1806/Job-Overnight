
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MandatoryRequirement(BaseModel):
    field: Literal[
        "state",
        "salary",
        "location",
        "title",
        "work_arrangement",
        "employment_type",
        "qualifications",
    ]

    equals: str | bool | int | float | list[str]


class CriteriaIn(BaseModel):
    minimum_salary: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=2,
    )

    minimum_match_score: int = Field(
        default=75,
        ge=75,
        le=100,
    )

    work_preference: dict[str, bool] = Field(
        default_factory=dict
    )

    mandatory_requirements: list[MandatoryRequirement] = Field(
        default_factory=list
    )


class CriteriaOut(CriteriaIn):
    model_config = ConfigDict(from_attributes=True)

    criteria_id: UUID
    user_id: UUID
