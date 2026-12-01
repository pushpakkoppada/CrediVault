from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .auth import auth_router
from .config import ROOT, Settings
from .expert_demo import expert_demo
from .models import Role
from .registration import registration_router

SCHEMA_REVISION = "0021_document_drive_links"
ROLE_CODES = {"applicant", "admin_department", "field_officer", "district_admin", "state_admin", "main_admin"}


class Health(BaseModel):
    service: Literal["credivault"] = "credivault"
    status: Literal["ok", "ready"]


class PublicRole(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    code: str
    title: str
    admin_level: int | None
    reports_to: str | None


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = create_engine(settings.database_url(), pool_pre_ping=True, connect_args=settings.database_connect_args(timeout=3))

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        engine.dispose()

    api = FastAPI(title="CrediVault Foundation API", version="0.1.0", lifespan=lifespan)

    api.include_router(registration_router(engine))
    api.include_router(auth_router(engine, settings))

    @api.exception_handler(RequestValidationError)
    async def validation_error(request, error):
        if request.url.path in {"/api/v1/registrations", "/api/v1/auth/reset-password", "/api/v1/support"} or request.url.path.startswith("/api/v1/applications"):
            # Validation details can echo passwords, financial data or application text.
            return JSONResponse(status_code=422, content={"detail": "Check your registration details and consent."})
        return await request_validation_exception_handler(request, error)

    @api.exception_handler(SQLAlchemyError)
    async def database_error(_request, _error):
        return JSONResponse(status_code=503, content={"detail": "Database or schema unavailable."})

    @api.get("/api/v1/health/live", response_model=Health, tags=["Health"])
    def liveness() -> Health:
        """API process check. A database connection is unnecessary."""
        return Health(status="ok")

    @api.get("/api/v1/health/ready", response_model=Health, tags=["Health"], responses={503: {"description": "Database or migration unavailable"}})
    def readiness() -> Health:
        """Check the current migration and the five required role records."""
        with engine.connect() as connection:
            revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
            roles = set(connection.scalars(select(Role.code)))
        if revision != SCHEMA_REVISION or roles != ROLE_CODES:
            raise HTTPException(503, "Database or schema unavailable.")
        return Health(status="ready")

    @api.get("/api/v1/roles", response_model=list[PublicRole], tags=["Reference"])
    def role_catalog() -> list[PublicRole]:
        """Public role titles and reporting lines. This endpoint grants no permissions."""
        with Session(engine) as session:
            rows = session.scalars(select(Role).order_by(Role.admin_level.asc().nulls_first()))
            return [PublicRole.model_validate(row) for row in rows]

    @api.get("/api/v1/expert-demo")
    def run_expert_demo(proof_accepted: bool = False):
        return expert_demo(proof_accepted)

    built_frontend = ROOT / "frontend" / "dist"
    if (built_frontend / "index.html").is_file():
        api.mount("/", StaticFiles(directory=built_frontend, html=True), name="frontend")
    return api


app = create_app()
