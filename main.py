from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

import models
from database import engine
from routers import (
    public_auth,
    public_centres,
    public_sos,
)


models.Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="HydroPath Public API",
    version="1.0.0",
    description="Backend API for HydroPath public-user features.",
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(public_centres.router)
app.include_router(public_auth.router)
app.include_router(public_sos.router)


@app.get("/")
def root():
    """Confirms that the HydroPath FastAPI application is running."""
    return {
        "message": "HydroPath Public API"
    }


@app.get("/health")
def health_check():
    """Tests whether the backend can connect successfully to PostgreSQL."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected",
        }

    except Exception as error:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(error),
        }