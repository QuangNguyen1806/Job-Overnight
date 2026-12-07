
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MatchCriteria
from app.routers.integration_auth import current_user_id

from app.schemas.criteria_schema import (
    CriteriaIn,
    CriteriaOut,
)


router = APIRouter(
    prefix="/api/criteria",
    tags=["match criteria"]
)


@router.get("", response_model=CriteriaOut)
def get_criteria(
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db),
):
    criteria = db.scalar(
        select(MatchCriteria).where(
            MatchCriteria.user_id == user_id
        )
    )

    if criteria is None:
        raise HTTPException(
            status_code=404,
            detail="Match criteria not configured."
        )

    return criteria


@router.put("", response_model=CriteriaOut)
def save_criteria(
    body: CriteriaIn,
    user_id: UUID = Depends(current_user_id),
    db: Session = Depends(get_db),
):
    values = body.model_dump()

    statement = insert(MatchCriteria).values(
        user_id=user_id,
        **values
    )

    statement = statement.on_conflict_do_update(
        index_elements=["user_id"],
        set_=values
    ).returning(MatchCriteria)

    criteria = db.scalars(
        statement,
        execution_options={"populate_existing": True}
    ).one()

    return criteria
