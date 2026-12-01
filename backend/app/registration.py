from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, StringConstraints, model_validator
from sqlalchemy import Engine
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .auth import hash_password
from .models import ApplicantAccount
from .staff_directory import DEMO_EMAIL_SUFFIXES


class Registration(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    email: EmailStr = Field(max_length=254)
    mobile: Annotated[str, StringConstraints(pattern=r"^[6-9][0-9]{9}$")]
    password: SecretStr = Field(min_length=12, max_length=128)
    confirmation: SecretStr = Field(max_length=128)
    consent: Literal[True]

    @model_validator(mode="after")
    def matching_passwords(self):
        if str(self.email).lower().endswith(DEMO_EMAIL_SUFFIXES):
            raise ValueError("Use an applicant email address")
        if self.password != self.confirmation:
            raise ValueError("Passwords must match")
        return self


def registration_router(engine: Engine) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["Registration"])
    @router.post("/registrations", status_code=201)
    def register(data: Registration):
        encoded_password = hash_password(data.password.get_secret_value())
        with Session(engine) as session, session.begin():
            statement = insert(ApplicantAccount).values(
                full_name=data.full_name, email=str(data.email).lower(), mobile=data.mobile,
                password_hash=encoded_password,
                consent_version="signup-v1", role_code="applicant",
            ).on_conflict_do_nothing().returning(ApplicantAccount.id)
            account_id = session.scalar(statement)
            if account_id is None:
                raise HTTPException(409, "An account already uses these contact details.")
        return {"status": "created"}

    return router
