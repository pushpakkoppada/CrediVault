from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, EmailStr, Field, SecretStr
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from .auth import Principal, _enforce_login_limit, hash_password
from .models import ApplicantAccount, AuthSession, StaffAccount, SupportRequest


class SupportMessage(BaseModel):
    kind: Literal["reset", "contact"]
    workspace: Literal["applicant", "staff"]
    email: EmailStr = Field(max_length=254)
    message: str = Field(default="", max_length=2000)


class ResetPassword(BaseModel):
    code: SecretStr = Field(min_length=32, max_length=100)
    password: SecretStr = Field(min_length=12, max_length=128)


def support_router(engine, authenticated):
    router = APIRouter()

    def admin(principal):
        if principal.account_kind != "staff" or principal.role_code != "main_admin":
            raise HTTPException(403, "Main Administrator access required.")

    @router.post("/support", status_code=202)
    def submit(data: SupportMessage, request: Request):
        _enforce_login_limit("support:" + (request.client.host if request.client else "unknown"))
        if data.kind == "contact" and not data.message.strip():
            raise HTTPException(422, "Enter your message.")
        with Session(engine) as db, db.begin():
            db.add(SupportRequest(kind=data.kind, workspace=data.workspace, email=str(data.email).lower(),
                                  message=data.message.strip()))
        return {"received": True}

    @router.get("/support")
    def inbox(principal: Annotated[Principal, authenticated]):
        admin(principal)
        with Session(engine) as db:
            return [{"id": r.id, "kind": r.kind, "workspace": r.workspace, "email": r.email,
                     "message": r.message, "created_at": r.created_at, "issued": bool(r.reset_digest)}
                    for r in db.scalars(select(SupportRequest).where(SupportRequest.closed.is_(False))
                                        .order_by(SupportRequest.created_at, SupportRequest.id).limit(100))]

    @router.post("/support/{ticket_id}/close", status_code=204)
    def close(ticket_id: int, principal: Annotated[Principal, authenticated]):
        admin(principal)
        with Session(engine) as db, db.begin():
            db.execute(update(SupportRequest).where(SupportRequest.id == ticket_id)
                       .values(closed=True, reset_digest=None))
        return Response(status_code=204)

    @router.post("/support/{ticket_id}/code")
    def issue_code(ticket_id: int, principal: Annotated[Principal, authenticated], response: Response):
        admin(principal)
        response.headers["Cache-Control"] = "no-store"
        with Session(engine) as db, db.begin():
            ticket = db.get(SupportRequest, ticket_id)
            if ticket is None or ticket.kind != "reset":
                raise HTTPException(404, "Reset request not found.")
            model = ApplicantAccount if ticket.workspace == "applicant" else StaffAccount
            account = db.scalar(select(model).where(model.email == ticket.email).with_for_update())
            if account is None or (model is StaffAccount and not account.active):
                raise HTTPException(409, "No active account matches this request.")
            db.refresh(ticket, with_for_update=True)
            if ticket.closed:
                raise HTTPException(409, "Request already closed.")
            code = token_urlsafe(32)
            db.execute(update(SupportRequest).where(SupportRequest.workspace == ticket.workspace,
                       SupportRequest.reset_account_id == account.id).values(reset_digest=None))
            ticket.reset_digest = sha256(code.encode()).hexdigest()
            ticket.reset_account_id = account.id
            ticket.expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        return {"code": code}

    @router.post("/auth/reset-password", status_code=204)
    def reset(data: ResetPassword, request: Request):
        _enforce_login_limit("reset:" + (request.client.host if request.client else "unknown"))
        digest = sha256(data.code.get_secret_value().encode()).hexdigest()
        invalid = HTTPException(400, "Invalid or expired reset code.")
        with Session(engine) as db, db.begin():
            ticket = db.scalar(select(SupportRequest).where(SupportRequest.reset_digest == digest))
            if ticket is None:
                raise invalid
            model = ApplicantAccount if ticket.workspace == "applicant" else StaffAccount
            account = db.get(model, ticket.reset_account_id, with_for_update=True)
            db.refresh(ticket, with_for_update=True)
            if (account is None or account.email != ticket.email or (model is StaffAccount and not account.active)
                    or ticket.closed or ticket.reset_digest != digest or not ticket.expires_at
                    or (ticket.expires_at if ticket.expires_at.tzinfo else ticket.expires_at.replace(tzinfo=timezone.utc)) <= datetime.now(timezone.utc)):
                raise invalid
            account.password_hash = hash_password(data.password.get_secret_value())
            ticket.closed = True
            ticket.reset_digest = None
            db.execute(delete(AuthSession).where(AuthSession.account_kind == ticket.workspace,
                                                 AuthSession.account_id == account.id))
        return Response(status_code=204)

    return router
