from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from database import get_db
from models import PublicSOSSubmission, PublicUser
from schemas import (
    ErrorResponse,
    PublicSOSCreateRequest,
    PublicSOSResponse,
)
from security import decode_access_token


router = APIRouter(
    prefix="/public/sos",
    tags=["Public SOS"],
)

DbDependency = Annotated[
    Session,
    Depends(get_db),
]


optional_bearer_scheme = HTTPBearer(
    auto_error=False,
)

OptionalBearerCredentials = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(optional_bearer_scheme),
]


def get_optional_public_user(
    credentials: OptionalBearerCredentials,
    db: DbDependency,
) -> PublicUser | None:
    """
    Return the logged-in public user when a bearer token is supplied.

    Return None when no token is supplied, allowing anonymous SOS
    submissions.

    Invalid, expired, or inactive-user tokens are rejected.
    """

    if credentials is None:
        return None

    if credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication scheme must be Bearer.",
            headers={
                "WWW-Authenticate": "Bearer",
            },
        )

    user_id = decode_access_token(
        credentials.credentials
    )

    try:
        user = (
            db.query(PublicUser)
            .filter(PublicUser.id == user_id)
            .first()
        )

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Public-user authentication is temporarily "
                "unavailable."
            ),
        ) from error

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "The authenticated public user no longer exists."
            ),
            headers={
                "WWW-Authenticate": "Bearer",
            },
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This public-user account is inactive.",
        )

    return user


OptionalPublicUser = Annotated[
    PublicUser | None,
    Depends(get_optional_public_user),
]


@router.post(
    "",
    response_model=PublicSOSResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a public SOS request",
    description=(
        "Stores an emergency SOS submission in PostgreSQL. "
        "A public-user login is optional. When a valid bearer token "
        "is supplied, the submission is linked to that public user."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ErrorResponse,
            "description": (
                "A supplied bearer token is invalid or expired."
            ),
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ErrorResponse,
            "description": (
                "The authenticated public-user account is inactive."
            ),
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": (
                "One or more SOS request fields are invalid."
            ),
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": (
                "PostgreSQL is temporarily unavailable."
            ),
        },
    },
)
def submit_public_sos(
    request: PublicSOSCreateRequest,
    current_user: OptionalPublicUser,
    db: DbDependency,
):
    new_submission = PublicSOSSubmission(
        public_user_id=(
            current_user.id
            if current_user is not None
            else None
        ),
        emergency_type=request.emergency_type,
        description=request.description,
        location_description=request.location_description,
        people_affected=request.people_affected,
        latitude=request.latitude,
        longitude=request.longitude,
        contact_name=request.contact_name,
        contact_phone=request.contact_phone,
        status="submitted",
    )

    try:
        db.add(new_submission)
        db.commit()
        db.refresh(new_submission)

        return new_submission

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "The SOS submission could not be stored. "
                "Please try again or contact emergency services "
                "directly."
            ),
        ) from error