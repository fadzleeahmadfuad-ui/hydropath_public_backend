from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)

from database import Base


class EvacuationCentre(Base):
    __tablename__ = "evacuation_centres"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    name = Column(
        String(200),
        nullable=False,
    )

    location = Column(
        String(200),
        nullable=False,
    )

    capacity = Column(
        Integer,
        nullable=False,
    )

    occupants = Column(
        Integer,
        nullable=False,
        default=0,
    )

    status = Column(
        String(30),
        nullable=False,
        default="Unknown",
    )

    latitude = Column(
        Float,
        nullable=False,
    )

    longitude = Column(
        Float,
        nullable=False,
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
    )

    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.now,
        onupdate=datetime.now,
    )


class PublicUser(Base):
    """
    Registered public-user account.

    This table is separate from any future admin-user table.
    """

    __tablename__ = "public_users"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    full_name = Column(
        String(120),
        nullable=False,
    )

    email = Column(
        String(255),
        nullable=False,
        unique=True,
        index=True,
    )

    phone_number = Column(
        String(30),
        nullable=True,
    )

    hashed_password = Column(
        String(255),
        nullable=False,
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
    )

    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.now,
    )

    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.now,
        onupdate=datetime.now,
    )


class PublicSOSSubmission(Base):
    """
    Emergency SOS submitted by a public user.

    public_user_id is optional so an emergency submission
    does not require registration or login.
    """

    __tablename__ = "public_sos_submissions"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    public_user_id = Column(
        Integer,
        ForeignKey("public_users.id"),
        nullable=True,
        index=True,
    )

    emergency_type = Column(
        String(40),
        nullable=False,
    )

    description = Column(
        String(1000),
        nullable=True,
    )

    location_description = Column(
        String(300),
        nullable=True,
    )

    people_affected = Column(
        Integer,
        nullable=False,
        default=1,
    )

    latitude = Column(
        Float,
        nullable=False,
    )

    longitude = Column(
        Float,
        nullable=False,
    )

    contact_name = Column(
        String(120),
        nullable=False,
    )

    contact_phone = Column(
        String(30),
        nullable=False,
    )

    status = Column(
        String(30),
        nullable=False,
        default="submitted",
    )

    created_at = Column(
        DateTime,
        nullable=False,
        default=datetime.now,
    )

    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.now,
        onupdate=datetime.now,
    )