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
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from database import get_db
from models import PublicUser
from schemas import (
    AccessTokenResponse,
    ErrorResponse,
    PublicUserLoginRequest,
    PublicUserRegisterRequest,
    PublicUserResponse,
)
from security import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    DUMMY_PASSWORD_HASH,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


router = APIRouter(
    prefix="/public/auth",
    tags=["Public Authentication"],
)

DbDependency = Annotated[
    Session,
    Depends(get_db),
]

bearer_scheme = HTTPBearer(
    auto_error=False,
)

BearerCredentials = Annotated[
    HTTPAuthorizationCredentials | None,
    Depends(bearer_scheme),
]


def resolve_current_public_user(
    credentials: BearerCredentials,
    db: DbDependency,
) -> PublicUser:
    """
    Validate the bearer token and retrieve its public user.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "Authentication credentials were not provided."
            ),
            headers={
                "WWW-Authenticate": "Bearer",
            },
        )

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


CurrentPublicUser = Annotated[
    PublicUser,
    Depends(resolve_current_public_user),
]


@router.post(
    "/register",
    response_model=PublicUserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a public user",
    description=(
        "Creates a public-user account in PostgreSQL. "
        "The password is securely hashed before storage."
    ),
    responses={
        status.HTTP_409_CONFLICT: {
            "model": ErrorResponse,
            "description": (
                "A public-user account already uses this email."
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
def register_public_user(
    request: PublicUserRegisterRequest,
    db: DbDependency,
):
    normalized_email = (
        str(request.email)
        .strip()
        .lower()
    )

    try:
        existing_user = (
            db.query(PublicUser)
            .filter(PublicUser.email == normalized_email)
            .first()
        )

        if existing_user is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "A public-user account with this email "
                    "already exists."
                ),
            )

        new_user = PublicUser(
            full_name=request.full_name,
            email=normalized_email,
            phone_number=request.phone_number,
            hashed_password=hash_password(
                request.password
            ),
            is_active=True,
        )

        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return new_user

    except HTTPException:
        raise

    except IntegrityError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "A public-user account with this email "
                "already exists."
            ),
        ) from error

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Public-user registration is temporarily "
                "unavailable."
            ),
        ) from error


@router.post(
    "/login",
    response_model=AccessTokenResponse,
    summary="Log in a public user",
    description=(
        "Checks a public user's email and password and returns "
        "a signed JWT access token."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ErrorResponse,
            "description": "Incorrect email or password.",
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ErrorResponse,
            "description": "The public-user account is inactive.",
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": (
                "PostgreSQL is temporarily unavailable."
            ),
        },
    },
)
def login_public_user(
    request: PublicUserLoginRequest,
    db: DbDependency,
):
    normalized_email = (
        str(request.email)
        .strip()
        .lower()
    )

    try:
        user = (
            db.query(PublicUser)
            .filter(PublicUser.email == normalized_email)
            .first()
        )

        if user is None:
            verify_password(
                request.password,
                DUMMY_PASSWORD_HASH,
            )

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password.",
                headers={
                    "WWW-Authenticate": "Bearer",
                },
            )

        password_is_correct = verify_password(
            request.password,
            user.hashed_password,
        )

        if not password_is_correct:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password.",
                headers={
                    "WWW-Authenticate": "Bearer",
                },
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This public-user account is inactive.",
            )

        access_token = create_access_token(
            user_id=user.id,
        )

        return AccessTokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in_minutes=(
                ACCESS_TOKEN_EXPIRE_MINUTES
            ),
        )

    except HTTPException:
        raise

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Public-user login is temporarily unavailable."
            ),
        ) from error


@router.get(
    "/me",
    response_model=PublicUserResponse,
    summary="Get the logged-in public user",
    description=(
        "Validates a bearer token and returns the associated "
        "active public-user account from PostgreSQL."
    ),
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "model": ErrorResponse,
            "description": (
                "The bearer token is missing, invalid, or expired."
            ),
        },
        status.HTTP_403_FORBIDDEN: {
            "model": ErrorResponse,
            "description": "The public-user account is inactive.",
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": (
                "PostgreSQL is temporarily unavailable."
            ),
        },
    },
)
def get_logged_in_public_user(
    current_user: CurrentPublicUser,
):
    return current_user