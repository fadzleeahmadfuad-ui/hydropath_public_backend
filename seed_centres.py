from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy.exc import SQLAlchemyError

from database import Base, SessionLocal, engine
from models import EvacuationCentre


DATA_FILE = (
    Path(__file__).resolve().parent
    / "data"
    / "PPS coordinates.xlsx"
)


def create_tables():
    """
    Creates database tables that do not already exist.

    Importing EvacuationCentre above ensures that SQLAlchemy knows
    about the evacuation_centres table.
    """
    Base.metadata.create_all(bind=engine)


def seed_centres():
    """
    Imports evacuation centres from the Excel file into PostgreSQL.

    """

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Evacuation centre data file was not found: {DATA_FILE}"
        )

    create_tables()

    workbook = load_workbook(
        filename=DATA_FILE,
        data_only=True,
        read_only=True,
    )

    worksheet = workbook.active
    db = SessionLocal()

    inserted_count = 0
    duplicate_count = 0
    invalid_count = 0

    try:
        for row_number, row in enumerate(
            worksheet.iter_rows(
                min_row=2,
                values_only=True,
            ),
            start=2,
        ):
            if len(row) < 5:
                print(
                    f"Row {row_number} skipped: "
                    "not enough columns."
                )
                invalid_count += 1
                continue

            name, location, capacity, latitude, longitude = row[:5]

            if any(
                value is None
                for value in (
                    name,
                    location,
                    capacity,
                    latitude,
                    longitude,
                )
            ):
                print(
                    f"Row {row_number} skipped: "
                   
                )
                invalid_count += 1
                continue

            name = str(name).strip()
            location = str(location).strip()

            if not name or not location:
                print(
                    f"Row {row_number} skipped: "
                  
                )
                invalid_count += 1
                continue

            try:
                capacity = int(capacity)
                latitude = float(latitude)
                longitude = float(longitude)
            except (TypeError, ValueError):
                print(
                    f"Row {row_number} skipped: "
                  
                )
                invalid_count += 1
                continue

            if capacity <= 0:
                print(
                    f"Row {row_number} skipped: "
                    
                )
                invalid_count += 1
                continue

            if not -90 <= latitude <= 90:
                print(
                    f"Row {row_number} skipped: "
                   
                )
                invalid_count += 1
                continue

            if not -180 <= longitude <= 180:
                print(
                    f"Row {row_number} skipped: "
                    
                )
                invalid_count += 1
                continue

            existing_centre = (
                db.query(EvacuationCentre)
                .filter(
                    EvacuationCentre.name == name,
                    EvacuationCentre.location == location,
                )
                .first()
            )

            if existing_centre is not None:
                duplicate_count += 1
                continue

            centre = EvacuationCentre(
                name=name,
                location=location,
                capacity=capacity,

                # These values are placeholders until live/admin
                # centre updates are implemented.
                occupants=0,
                status="Unknown",
                is_active=True,

                latitude=latitude,
                longitude=longitude,
            )

            db.add(centre)
            inserted_count += 1

        db.commit()

        print("\nEvacuation centre import completed.")
        print(f"Inserted: {inserted_count}")
        print(f"Existing duplicates skipped: {duplicate_count}")
        print(f"Invalid rows skipped: {invalid_count}")

    except SQLAlchemyError as error:
        db.rollback()

        print("\nDatabase error: the import was cancelled.")
        print("Check your PostgreSQL connection and table settings.")

        raise error

    finally:
        db.close()
        workbook.close()


if __name__ == "__main__":
    seed_centres()