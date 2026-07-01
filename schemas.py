from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


class ErrorResponse(BaseModel):
    detail: str


# ---------------------------------------------------------
# Public evacuation centre schemas
# ---------------------------------------------------------

class EvacuationCentreResponse(BaseModel):
    id: int = Field(
        gt=0,
        description="Unique evacuation centre database ID.",
    )

    name: str = Field(
        min_length=1,
        max_length=200,
        description="Official or commonly used evacuation centre name.",
    )

    location: str = Field(
        min_length=1,
        max_length=200,
        description="Area or locality where the centre is located.",
    )

    capacity: int = Field(
        gt=0,
        description="Maximum centre capacity stored in PostgreSQL.",
    )

    occupants: int = Field(
        ge=0,
        description=(
            "Current recorded occupants. This is placeholder data "
            "until live or admin updates are implemented."
        ),
    )

    status: str = Field(
        min_length=1,
        max_length=30,
        description=(
            "Operational centre status. Currently placeholder data "
            "unless updated by an authorised source."
        ),
    )

    latitude: float = Field(
        ge=-90,
        le=90,
        description="Centre latitude stored in PostgreSQL.",
    )

    longitude: float = Field(
        ge=-180,
        le=180,
        description="Centre longitude stored in PostgreSQL.",
    )

    is_active: bool = Field(
        description=(
            "Determines whether the centre is visible to public users."
        ),
    )

    updated_at: datetime = Field(
        description="Time when the database record was last updated.",
    )

    record_source: Literal["postgresql"] = Field(
        default="postgresql",
    )

    operational_data_type: Literal["placeholder"] = Field(
        default="placeholder",
    )

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------
# Public-user authentication schemas
# ---------------------------------------------------------

class PublicUserRegisterRequest(BaseModel):
    full_name: str = Field(
        min_length=2,
        max_length=120,
        examples=["Fadzlee Ahmad"],
    )

    email: EmailStr = Field(
        examples=["fadzlee@example.com"],
    )

    phone_number: str | None = Field(
        default=None,
        min_length=7,
        max_length=30,
        pattern=r"^\+?[0-9][0-9\s\-()]{6,29}$",
        examples=["+60123456789"],
    )

    password: str = Field(
        min_length=8,
        max_length=128,
        examples=["FloodSafe123"],
    )

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str):
        cleaned_name = " ".join(value.split())

        if not cleaned_name:
            raise ValueError("Full name cannot be empty.")

        return cleaned_name

    @field_validator("phone_number", mode="before")
    @classmethod
    def clean_phone_number(cls, value):
        if value is None:
            return None

        cleaned_number = str(value).strip()

        if not cleaned_number:
            return None

        return cleaned_number

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str):
        if not any(character.isalpha() for character in value):
            raise ValueError(
                "Password must contain at least one letter."
            )

        if not any(character.isdigit() for character in value):
            raise ValueError(
                "Password must contain at least one number."
            )

        return value


class PublicUserLoginRequest(BaseModel):
    email: EmailStr = Field(
        examples=["macammanakitaniguys@example.com"],
    )

    password: str = Field(
        min_length=1,
        max_length=128,
        examples=["banjir123"],
    )


class PublicUserResponse(BaseModel):
    id: int = Field(gt=0)

    full_name: str

    email: EmailStr

    phone_number: str | None

    is_active: bool

    created_at: datetime

    updated_at: datetime

    account_type: Literal["public_user"] = "public_user"

    model_config = ConfigDict(from_attributes=True)


class AccessTokenResponse(BaseModel):
    access_token: str

    token_type: Literal["bearer"] = "bearer"

    expires_in_minutes: int = Field(
        gt=0,
    )

# ---------------------------------------------------------
# Public SOS submission schemas
# ---------------------------------------------------------

EmergencyType = Literal[
    "medical",
    "trapped",
    "evacuation",
    "flood",
    "other",
]

SOSStatus = Literal[
    "submitted",
    "acknowledged",
    "assigned",
    "resolved",
    "cancelled",
]


class PublicSOSCreateRequest(BaseModel):
    emergency_type: EmergencyType = Field(
        description="The type of emergency assistance required.",
        examples=["evacuation"],
    )

    description: str | None = Field(
        default=None,
        max_length=1000,
        examples=[
            "Water is entering the house and an elderly person "
            "needs evacuation."
        ],
    )

    location_description: str | None = Field(
        default=None,
        max_length=300,
        examples=["Near the community hall in Kampung Example"],
    )

    people_affected: int = Field(
        default=1,
        ge=1,
        le=1000,
        description="Number of people who require assistance.",
        examples=[3],
    )

    latitude: float = Field(
        ge=-90,
        le=90,
        examples=[5.9161],
    )

    longitude: float = Field(
        ge=-180,
        le=180,
        examples=[116.1093],
    )

    contact_name: str = Field(
        min_length=2,
        max_length=120,
        examples=["HydroPath Test User"],
    )

    contact_phone: str = Field(
        min_length=7,
        max_length=30,
        pattern=r"^\+?[0-9][0-9\s\-()]{6,29}$",
        examples=["+60123456789"],
    )

    @field_validator(
        "description",
        "location_description",
        mode="before",
    )
    @classmethod
    def clean_optional_text(cls, value):
        if value is None:
            return None

        cleaned_value = " ".join(str(value).split())

        if not cleaned_value:
            return None

        return cleaned_value

    @field_validator("contact_name")
    @classmethod
    def clean_contact_name(cls, value: str):
        return " ".join(value.split())

    @field_validator("contact_phone")
    @classmethod
    def clean_contact_phone(cls, value: str):
        return value.strip()


class PublicSOSResponse(BaseModel):
    id: int = Field(gt=0)

    public_user_id: int | None = Field(
        default=None,
        description=(
            "Registered public-user ID, or null when the SOS "
            "was submitted without login."
        ),
    )

    emergency_type: EmergencyType

    description: str | None

    location_description: str | None

    people_affected: int = Field(ge=1)

    latitude: float = Field(ge=-90, le=90)

    longitude: float = Field(ge=-180, le=180)

    contact_name: str

    contact_phone: str

    status: SOSStatus

    created_at: datetime

    updated_at: datetime

    record_source: Literal["postgresql"] = "postgresql"

    model_config = ConfigDict(from_attributes=True)