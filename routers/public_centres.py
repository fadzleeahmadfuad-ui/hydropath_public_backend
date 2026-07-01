from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Path,
    status,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from database import get_db
from models import EvacuationCentre
from schemas import ErrorResponse, EvacuationCentreResponse


router = APIRouter(
    prefix="/public/centres",
    tags=["Public Evacuation Centres"],
)

DbDependency = Annotated[Session, Depends(get_db)]

CentreId = Annotated[
    int,
    Path(
        gt=0,
        description="Evacuation centre database ID.",
        examples=[1],
    ),
]


@router.get(
    "",
    response_model=list[EvacuationCentreResponse],
    summary="List public evacuation centres",
    description=(
        "Returns all active evacuation centres stored in PostgreSQL. "
        "Centre names, locations, capacities, and coordinates come "
        "from the database. Occupancy and operational status are "
        "currently placeholder data."
    ),
    responses={
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": "PostgreSQL is temporarily unavailable.",
        },
    },
)
def get_all_centres(db: DbDependency):
    try:
        centres = (
            db.query(EvacuationCentre)
            .filter(EvacuationCentre.is_active.is_(True))
            .order_by(EvacuationCentre.name.asc())
            .all()
        )

        return centres

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Evacuation centre data is temporarily unavailable."
            ),
        ) from error


@router.get(
    "/{centre_id}",
    response_model=EvacuationCentreResponse,
    summary="Get one public evacuation centre",
    description=(
        "Returns one active evacuation centre from PostgreSQL using "
        "its database ID."
    ),
    responses={
        status.HTTP_404_NOT_FOUND: {
            "model": ErrorResponse,
            "description": "The evacuation centre does not exist.",
        },
        status.HTTP_422_UNPROCESSABLE_ENTITY: {
            "description": "The centre ID is invalid.",
        },
        status.HTTP_503_SERVICE_UNAVAILABLE: {
            "model": ErrorResponse,
            "description": "PostgreSQL is temporarily unavailable.",
        },
    },
)
def get_centre_by_id(
    centre_id: CentreId,
    db: DbDependency,
):
    try:
        centre = (
            db.query(EvacuationCentre)
            .filter(
                EvacuationCentre.id == centre_id,
                EvacuationCentre.is_active.is_(True),
            )
            .first()
        )

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Evacuation centre data is temporarily unavailable."
            ),
        ) from error

    if centre is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evacuation centre not found.",
        )

    return centre