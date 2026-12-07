
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User

from app.schemas.auth_schema import (
    RegisterRequest,
    LoginRequest,
    UserResponse,
    TokenResponse
)

from app.services.auth_service import (
    AuthService,
    EmailAlreadyExistsError,
    create_access_token
)

from app.routers.integration_auth import current_user


router = APIRouter(
    prefix="/api/auth",
    tags=["authentication"]
)


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    body: RegisterRequest,
    db: Session = Depends(get_db)
):
    service = AuthService(db)

    if not body.name.strip():
        raise HTTPException(
            status_code=422,
            detail="Name cannot be empty"
        )

    try:
        user = service.register(body)

    except EmailAlreadyExistsError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists"
        )

    return TokenResponse(
        access_token=create_access_token(user.user_id),
        user=UserResponse.model_validate(user)
    )


@router.post(
    "/login",
    response_model=TokenResponse
)
def login(
    body: LoginRequest,
    db: Session = Depends(get_db)
):
    service = AuthService(db)

    user = service.authenticate(
        str(body.email),
        body.password
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return TokenResponse(
        access_token=create_access_token(user.user_id),
        user=UserResponse.model_validate(user)
    )


@router.get(
    "/me",
    response_model=UserResponse
)
def get_me(
    user: User = Depends(current_user)
):
    return user
