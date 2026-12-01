from dataclasses import dataclass
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from hashlib import sha256, scrypt
from hmac import compare_digest
from pathlib import Path
import json
import logging
import re
from urllib.request import Request as UrlRequest, urlopen
from urllib.error import HTTPError, URLError
from sqlite3 import IntegrityError as LocalIntegrityError
from secrets import token_bytes, token_urlsafe
from threading import BoundedSemaphore
from threading import Lock
from time import monotonic, sleep
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, Cookie, Depends, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, EmailStr, Field, SecretStr, StringConstraints, computed_field
from sqlalchemy import Engine, case, delete, false, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .assessment import assess_evidence
from .config import Settings
from .demo_applications import demo_applications
from .document_rules import PURPOSE_OPTIONS, RULE_SET_VERSION, apply_requirement_policies, document_requirement_catalog, generate_requirements
from .models import ApplicationDocument, ApplicationDocumentReviewEvent, ApplicantAccount, AuthSession, DocumentRequirementPolicy, EligibilityAssessment, LoanApplication, LoanApplicationEvent, Role, ReviewPolicy, StaffAccount
from .staff_directory import DEMO_APPLICANT_EMAIL_SUFFIX, DEMO_EMAIL_SUFFIXES, DEMO_SESSION_PREFIX, DemoApplicant, DemoSessions, DirectoryOfficer, applicant_directory_page, directory_page, load_directory
from .workspace_records import workspace_records

SESSION_COOKIE = "credivault_session"
chat_logger = logging.getLogger("uvicorn.error")
SESSION_LIFETIME = timedelta(hours=8)
HASH_N, HASH_R, HASH_P = 32768, 8, 3
_hashing_slots = BoundedSemaphore(2)
_login_attempts: dict[str, deque[float]] = defaultdict(deque)
_login_attempts_lock = Lock()


def _enforce_login_limit(client_address: str) -> None:
    now = monotonic()
    with _login_attempts_lock:
        recent = _login_attempts[client_address]
        while recent and now - recent[0] >= 60:
            recent.popleft()
        if len(recent) >= 10:
            raise HTTPException(429, "Too many sign-in attempts. Wait a minute and try again.")
        recent.append(now)
        if len(_login_attempts) > 4096:
            for address in list(_login_attempts):
                attempts = _login_attempts[address]
                while attempts and now - attempts[0] >= 60:
                    attempts.popleft()
                if not attempts:
                    del _login_attempts[address]
            while len(_login_attempts) > 4096:
                _login_attempts.pop(next(iter(_login_attempts)))


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=1, max_length=128)
    workspace: Literal["applicant", "staff"]


class FeedbackRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rating: int = Field(ge=1, le=5)
    process_rating: int | None = Field(default=None, ge=1, le=5)
    navigation_rating: int | None = Field(default=None, ge=1, le=5)
    timeliness_rating: int | None = Field(default=None, ge=1, le=5)
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


class CrediMateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    messages: list[dict[str, str]] = Field(min_length=1, max_length=20)


class MemberRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=100)]
    email: EmailStr = Field(max_length=254)
    mobile: Annotated[str, StringConstraints(pattern=r"^[0-9]{10}$")]
    role: Literal["field_officer", "district_admin", "state_admin"]
    state: int
    district: int | None = None
    subdistrict: int | None = None


class DocumentContextRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    purpose_type: str | None = Field(default=None, max_length=40)
    applicant_type: Literal["salaried", "self_employed", "professional", "pensioner", "student", "farmer", "other"] | None = None
    age: int | None = Field(default=None, ge=0, le=120)
    has_co_applicant: bool = False
    has_guarantor: bool = False
    secured: bool = False
    collateral_available: bool = False
    education_location: Literal["domestic", "overseas"] | None = None
    home_transaction: Literal["purchase_new", "purchase_resale", "construction", "extension", "renovation", "balance_transfer"] | None = None
    vehicle_condition: Literal["new_vehicle", "used_vehicle"] | None = None
    business_constitution: Literal["sole_proprietorship", "partnership", "llp", "private_company", "public_company", "trust_society"] | None = None
    agriculture_land_status: Literal["owner", "tenant", "sharecropper", "group", "not_applicable"] | None = None
    medical_treatment: Literal["hospitalization", "surgery", "outpatient", "reimbursement", "other_medical"] | None = None
    patient_is_applicant: bool | None = None


class PublicIdentity(BaseModel):
    account_kind: Literal["applicant", "staff"]
    full_name: str
    email: EmailStr
    role_code: str
    role_title: str
    directory_only: bool = False
    demo_applicant: bool = False
    territory: str | None = None


class LoanApplicationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    loan_category: Literal["personal", "home", "education", "vehicle", "business", "agriculture", "medical"]
    requested_amount: int = Field(ge=1000, le=100_000_000)
    tenure_months: int = Field(ge=1, le=360)
    purpose: Annotated[str, StringConstraints(strip_whitespace=True, min_length=10, max_length=500)]
    monthly_income: int = Field(ge=0, le=100_000_000)
    employment_type: Literal["salaried", "self_employed", "agriculture", "other"]
    document_context: DocumentContextRequest = Field(default_factory=DocumentContextRequest)
    subdistrict_code: int | None = Field(default=None, ge=1)
    consent: Literal[True]


class DocumentRequirementPreviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    loan_category: Literal["personal", "home", "education", "vehicle", "business", "agriculture", "medical"]
    employment_type: Literal["salaried", "self_employed", "agriculture", "other"]
    context: DocumentContextRequest = Field(default_factory=DocumentContextRequest)


def validate_document_context(loan_category: str, context: DocumentContextRequest) -> dict:
    values = context.model_dump(exclude_none=True)
    valid_purposes = {key for key, _ in PURPOSE_OPTIONS.get(loan_category, [])}
    if values.get("purpose_type") not in valid_purposes:
        raise HTTPException(422, "Choose a specific purpose for this loan category.")
    if loan_category == "business" and not values.get("business_constitution"):
        raise HTTPException(422, "Choose the business constitution to generate its document checklist.")
    if loan_category == "agriculture" and not values.get("agriculture_land_status"):
        raise HTTPException(422, "Choose the land or cultivation status to generate its document checklist.")
    return values


class LoanApplicationStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["in_review", "information_requested", "review_completed", "approved", "rejected"]
    reason: str | None = Field(default=None, max_length=500)


class PublicLoanApplication(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    loan_category: str
    requested_amount: int
    tenure_months: int
    purpose: str
    monthly_income: int
    employment_type: str
    document_context: dict
    status: str
    rejection_reason: str | None = None
    created_at: datetime
    updated_at: datetime


    @computed_field
    @property
    def review_role(self) -> str:
        return review_authority(self.requested_amount)

    @computed_field
    @property
    def physical_verification(self) -> str:
        if self.requested_amount < 200_000:
            return "none_required"
        if self.requested_amount < DISTRICT_LIMIT:
            return "simple"
        return "enhanced"


class QueueLoanApplication(PublicLoanApplication):
    applicant_name: str
    applicant_email: EmailStr
    assigned_staff_name: str | None = None
    assigned_to_me: bool = False
    can_take_review: bool = False


class LoanApplicationEventView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    event_type: Literal["submitted", "assigned", "status_changed"]
    actor_name: str
    actor_role: str
    from_status: str | None
    to_status: str | None
    note: str | None = None
    created_at: datetime


class ApplicationDocumentView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    original_filename: str
    content_type: str
    drive_url: str | None = None
    document_type: str | None = None
    uploaded_by_staff_id: int | None = None
    version_number: int
    supersedes_document_id: str | None
    size_bytes: int
    review_status: Literal["pending", "accepted", "rejected"]
    review_note: str | None
    created_at: datetime
    reviewed_at: datetime | None


class ApplicationDocumentReviewEventView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    document_id: str
    reviewer_name: str
    reviewer_role: str
    from_status: Literal["pending", "accepted", "rejected"]
    to_status: Literal["accepted", "rejected"]
    note: str | None
    created_at: datetime


class ApplicationDocumentReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["accepted", "rejected"]
    note: str | None = Field(default=None, max_length=500)


class DocumentRequirementPolicyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    classification: Literal["mandatory", "conditional", "optional", "not_applicable"]


class CustomProofRequest(DocumentRequirementPolicyRequest):
    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


def category_requirements(policies, category, employment, context):
    requirements = generate_requirements(category, employment, context)
    for policy in policies:
        if policy.custom_label:
            requirements.append({"id": policy.document_type, "label": policy.custom_label,
                                 "classification": policy.classification, "reason": "Requested by the administrator."})
    return apply_requirement_policies(requirements, {p.document_type: p.classification for p in policies})


def load_policies(db, category):
    return list(db.scalars(select(DocumentRequirementPolicy).where(
        DocumentRequirementPolicy.loan_category == category).order_by(DocumentRequirementPolicy.document_type)))


class WhatIfAssessmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    monthly_income: int | None = Field(default=None, ge=0, le=100_000_000)
    emi_burden_band: Literal["low", "moderate", "high"] | None = None
    credit_history: Literal["good", "thin", "adverse"] | None = None
    bank_cashflow: Literal["positive", "variable", "negative"] | None = None


@dataclass(frozen=True)
class Principal:
    account_kind: Literal["applicant", "staff"]
    account_id: int
    full_name: str
    email: str
    role_code: str
    role_title: str
    directory_officer: DirectoryOfficer | None = None
    demo_applicant: bool = False
    territory: str | None = None
    territory_codes: dict | None = None

    def public(self) -> PublicIdentity:
        return PublicIdentity(
            account_kind=self.account_kind, full_name=self.full_name, email=self.email,
            role_code=self.role_code, role_title=self.role_title,
            directory_only=self.directory_officer is not None,
            demo_applicant=self.demo_applicant,
            territory=self.territory,
        )


def staff_territory_label(account: StaffAccount | ApplicantAccount) -> str | None:
    if not isinstance(account, StaffAccount) or not account.territory:
        return None
    return ", ".join(account.territory[key] for key in ("subdistrict_name", "district_name", "state_name")
                     if account.territory.get(key)) or None


DISTRICT_LIMIT = 1_000_000
STATE_LIMIT = 5_000_000


APPROVAL_LIMITS = {"admin_department": 200_000, "district_admin": DISTRICT_LIMIT,
                   "state_admin": STATE_LIMIT}


def review_authority(amount: int) -> str:
    return next((role for role, limit in APPROVAL_LIMITS.items() if amount <= limit), "main_admin")


def within_approval_limit(role: str, amount: int) -> bool:
    return role == "main_admin" or (role in APPROVAL_LIMITS and amount <= APPROVAL_LIMITS[role])


def review_scope(role: str):
    if role in APPROVAL_LIMITS:
        return LoanApplication.requested_amount <= APPROVAL_LIMITS[role]
    return false()


def matches_territory(scope: dict, location: dict) -> bool:
    return all(location.get(key) == code for key, code in territory_codes(scope).items())


def territory_codes(scope: dict) -> dict:
    return {key: scope[key] for key in ("state_code", "district_code", "subdistrict_code") if scope.get(key) is not None}


def application_territory_conditions(scope: dict) -> list:
    return [LoanApplication.document_context["territory"][key].as_integer() == code
            for key, code in territory_codes(scope).items()]


def may_review(principal: Principal, application: LoanApplication) -> bool:
    return (principal.account_kind == "staff"
            and (not principal.territory_codes or matches_territory(
                principal.territory_codes, (application.document_context or {}).get("territory") or {},
            ))
            and within_approval_limit(principal.role_code, application.requested_amount)
            and application.status not in {"draft", "cancelled", "rejected"})


def may_access_review(principal: Principal, application: LoanApplication) -> bool:
    return may_review(principal, application) and application.assigned_staff_id in (None, principal.account_id)


ApplicationStage = Literal["received", "pending", "on_courier", "on_inspection", "done", "approved"]
APPLICATION_STAGES = {
    "draft": "pending", "submitted": "pending", "in_review": "pending", "information_requested": "pending",
    "on_courier": "on_courier", "on_inspection": "on_inspection", "review_completed": "done", "approved": "done", "rejected": "done",
}
FEEDBACK_RATINGS = ("process_rating", "navigation_rating", "timeliness_rating")


def may_inspect(principal: Principal, application: LoanApplication) -> bool:
    if principal.account_kind != "staff":
        return False
    if application.status == "draft":
        return False
    if principal.role_code == "main_admin":
        return True
    scope = principal.territory_codes
    if scope:
        return matches_territory(scope, (application.document_context or {}).get("territory") or {})
    return may_access_review(principal, application)


def open_inspection():
    return (LoanApplication.inspection_officer_id.is_not(None) & LoanApplication.inspection_completed_at.is_(None)
            & LoanApplication.status.notin_(["cancelled", "approved", "review_completed"]))


def can_submit_inspection(principal: Principal, application: LoanApplication) -> bool:
    return (principal.role_code == "field_officer" and principal.account_kind == "staff"
            and application.inspection_officer_id == principal.account_id and may_inspect(principal, application)
            and not application.inspection_completed_at and application.status not in {"approved", "rejected", "cancelled", "review_completed"})


class InspectionAssignment(BaseModel):
    officer_id: int = Field(gt=0)


class InspectionReport(BaseModel):
    findings: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


def hash_password(password: str) -> str:
    if not _hashing_slots.acquire(blocking=False):
        raise HTTPException(429, "Credential processing is busy. Try again shortly.")
    try:
        salt = token_bytes(16)
        digest = scrypt(password.encode("utf-8"), salt=salt, n=HASH_N, r=HASH_R, p=HASH_P,
                        maxmem=64 * 1024 * 1024)
        return f"scrypt${HASH_N}${HASH_R}${HASH_P}${salt.hex()}${digest.hex()}"
    finally:
        _hashing_slots.release()


def _verify_password(password: str, encoded: str | None) -> bool:
    if not _hashing_slots.acquire(blocking=False):
        raise HTTPException(429, "Sign-in is busy. Try again shortly.")
    try:
        if not encoded:
            # Spend the same scrypt work for an unknown email to reduce account enumeration by timing.
            scrypt(password.encode("utf-8"), salt=b"credivault-dummy-salt", n=HASH_N, r=HASH_R, p=HASH_P,
                   maxmem=64 * 1024 * 1024)
            return False
        try:
            scheme, n, r, p, salt_hex, digest_hex = encoded.split("$", 5)
            if scheme != "scrypt" or (int(n), int(r), int(p)) != (HASH_N, HASH_R, HASH_P):
                return False
            salt, expected = bytes.fromhex(salt_hex), bytes.fromhex(digest_hex)
            if len(salt) != 16 or len(expected) != 64:
                return False
            actual = scrypt(password.encode("utf-8"), salt=salt, n=HASH_N, r=HASH_R, p=HASH_P,
                            maxmem=64 * 1024 * 1024, dklen=len(expected))
            return compare_digest(actual, expected)
        except (ValueError, TypeError):
            return False
    finally:
        _hashing_slots.release()


def _identity(db: Session, account_kind: Literal["applicant", "staff"], account_id: int) -> Principal | None:
    if account_kind == "applicant":
        account = db.get(ApplicantAccount, account_id)
        if account is None:
            return None
    else:
        account = db.get(StaffAccount, account_id)
        if account is None or not account.active:
            return None
    role = db.get(Role, account.role_code)
    if role is None:
        return None
    return Principal(account_kind, account.id, account.full_name, account.email, role.code, role.title,
                     territory=staff_territory_label(account),
                     territory_codes=territory_codes(account.territory or {}) if isinstance(account, StaffAccount) else None)


def auth_router(engine: Engine, settings: Settings) -> APIRouter:
    router = APIRouter(prefix="/api/v1", tags=["Authentication"])
    demo_sessions = DemoSessions()

    def demo_principal(officer: DirectoryOfficer | DemoApplicant) -> Principal:
        if isinstance(officer, DemoApplicant):
            return Principal("applicant", 0, officer.name, officer.email, "applicant", "Applicant", demo_applicant=True)
        return Principal("staff", 0, officer.name, officer.email, officer.role_code, officer.role_title, officer)

    def set_session_cookie(request: Request, response: Response, token: str) -> None:
        response.set_cookie(
            key=SESSION_COOKIE, value=token, max_age=int(SESSION_LIFETIME.total_seconds()),
            httponly=True, secure=settings.session_cookie_secure or request.url.scheme == "https", samesite="strict", path="/",
        )

    def current_principal(request: Request, credivault_session: Annotated[str | None, Cookie()] = None) -> Principal:
        if not credivault_session or len(credivault_session) > 128:
            raise HTTPException(401, "Sign-in required.")
        if credivault_session.startswith(DEMO_SESSION_PREFIX):
            if request.client is None or request.client.host not in {"127.0.0.1", "::1"}:
                raise HTTPException(401, "Sign-in required.")
            officer = demo_sessions.get(credivault_session)
            if officer is None:
                raise HTTPException(401, "Sign-in required.")
            return demo_principal(officer)
        digest = sha256(credivault_session.encode("utf-8")).hexdigest()
        with Session(engine) as db:
            auth_session = db.scalar(select(AuthSession).where(AuthSession.token_hash == digest,
                                     AuthSession.expires_at > func.now()))
            if auth_session is None:
                raise HTTPException(401, "Sign-in required.")
            principal = _identity(db, auth_session.account_kind, auth_session.account_id)
            if principal is None or principal.role_code != auth_session.role_code:
                db.execute(delete(AuthSession).where(AuthSession.token_hash == digest))
                db.commit()
                raise HTTPException(401, "Sign-in required.")
            return principal

    signed_in = Depends(current_principal)

    def application_principal(principal: Annotated[Principal, signed_in]) -> Principal:
        if principal.directory_officer is not None or principal.demo_applicant:
            raise HTTPException(403, "Demo workspace access only.")
        return principal

    authenticated = Depends(application_principal)
    from .account_support import support_router
    router.include_router(support_router(engine, authenticated))


    def build_application_assessment(
        db: Session, application: LoanApplication, what_if_income: int | None = None,
        what_if_evidence: dict[str, str] | None = None, *, include_report: bool = False,
    ):
        documents = list(db.scalars(
            select(ApplicationDocument).where(ApplicationDocument.application_id == application.id)
        ))
        income_policy = db.get(ReviewPolicy, application.loan_category)
        document_policies = list(db.scalars(select(DocumentRequirementPolicy).where(
            DocumentRequirementPolicy.loan_category == application.loan_category
        )))
        requirements = category_requirements(document_policies, application.loan_category,
                                             application.employment_type, application.document_context)
        return assess_evidence(
            application, requirements, documents, income_policy,
            max((item.version for item in document_policies), default=0), what_if_income, what_if_evidence,
            include_report=include_report,
        )

    @router.post("/auth/login", response_model=PublicIdentity)
    def login(data: LoginRequest, request: Request, response: Response):
        address = request.client.host if request.client else "unknown"
        _enforce_login_limit(address)
        email = str(data.email).strip().lower()
        if email.endswith(DEMO_EMAIL_SUFFIXES):
            demo_kind = "applicant" if email.endswith(DEMO_APPLICANT_EMAIL_SUFFIX) else "staff"
            if data.workspace != demo_kind or address not in {"127.0.0.1", "::1"}:
                raise HTTPException(401, "Email, password or workspace is incorrect.")
            result = demo_sessions.login(email, data.password.get_secret_value())
            if result is None:
                raise HTTPException(401, "Email, password or workspace is incorrect.")
            officer, token = result
            set_session_cookie(request, response, token)
            return demo_principal(officer).public()
        with Session(engine) as db:
            applicant = db.scalar(select(ApplicantAccount).where(ApplicantAccount.email == email).with_for_update())
            staff = db.scalar(select(StaffAccount).where(StaffAccount.email == email).with_for_update())
            # Cross-table duplicate emails are rejected during staff provisioning; fail closed if present.
            if bool(applicant) == bool(staff):
                _verify_password(data.password.get_secret_value(), None)
                raise HTTPException(401, "Email, password or workspace is incorrect.")
            account_kind: Literal["applicant", "staff"] = "applicant" if applicant else "staff"
            account = applicant or staff
            assert account is not None
            if not _verify_password(data.password.get_secret_value(), account.password_hash):
                raise HTTPException(401, "Email, password or workspace is incorrect.")
            if account_kind != data.workspace:
                raise HTTPException(401, "Email, password or workspace is incorrect.")
            if account_kind == "staff" and not account.active:
                raise HTTPException(401, "Email, password or workspace is incorrect.")
            role = db.get(Role, account.role_code)
            if role is None or (account_kind == "staff" and role.code == "applicant"):
                raise HTTPException(401, "Email, password or workspace is incorrect.")
            raw_token = token_urlsafe(32)
            session_hash = sha256(raw_token.encode("utf-8")).hexdigest()
            expires_at = datetime.now(timezone.utc) + SESSION_LIFETIME
            db.execute(delete(AuthSession).where(AuthSession.expires_at <= datetime.now(timezone.utc)))
            db.add(AuthSession(token_hash=session_hash, account_kind=account_kind, account_id=account.id,
                               role_code=role.code, expires_at=expires_at))
            db.commit()
            set_session_cookie(request, response, raw_token)
            return PublicIdentity(account_kind=account_kind, full_name=account.full_name,
                                  email=account.email, role_code=role.code, role_title=role.title,
                                  territory=staff_territory_label(account))

    @router.post("/auth/logout", status_code=204)
    def logout(request: Request, response: Response, credivault_session: Annotated[str | None, Cookie()] = None):
        if credivault_session and len(credivault_session) <= 128:
            if credivault_session.startswith(DEMO_SESSION_PREFIX):
                demo_sessions.revoke(credivault_session)
            else:
                digest = sha256(credivault_session.encode("utf-8")).hexdigest()
                with Session(engine) as db, db.begin():
                    db.execute(delete(AuthSession).where(AuthSession.token_hash == digest))
        response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="strict",
                              secure=settings.session_cookie_secure or request.url.scheme == "https")
        response.status_code = 204
        return response

    @router.get("/auth/me", response_model=PublicIdentity)
    def me(principal: Annotated[Principal, signed_in]):
        return principal.public()

    @router.get("/staff-directory")
    def staff_directory(
        principal: Annotated[Principal, signed_in],
        response: Response,
        role: Literal["field_officer", "district_admin", "state_admin", "main_admin"] | None = None,
        state: Annotated[int | None, Query(ge=1)] = None,
        district: Annotated[int | None, Query(ge=1)] = None,
        q: Annotated[str, Query(max_length=120)] = "",
        offset: Annotated[int, Query(ge=0)] = 0,
        limit: Annotated[int, Query(ge=1, le=100)] = 25,
        source: Literal["demo", "live"] = "demo",
    ):
        if principal.account_kind != "staff":
            raise HTTPException(403, "Staff directory access required.")
        response.headers["Cache-Control"] = "no-store"
        if source == "live":
            if principal.directory_officer is not None or (principal.role_code != "main_admin" and not principal.territory_codes):
                raise HTTPException(403, "Portal staff directory access required.")
            with Session(engine) as db:
                statement = select(StaffAccount.full_name.label("name"), StaffAccount.email, StaffAccount.active, StaffAccount.territory,
                                   Role.title.label("role_title")).join(Role, StaffAccount.role_code == Role.code)
                if principal.role_code != "main_admin":
                    for key, code in (principal.territory_codes or {}).items():
                        statement = statement.where(StaffAccount.territory[key].as_integer() == code)
                roster = statement.add_columns(StaffAccount.role_code).subquery()
                role_counts = dict(db.execute(select(roster.c.role_code, func.count()).group_by(roster.c.role_code)).all())
                if role:
                    statement = statement.where(StaffAccount.role_code == role)
                query = q.strip()
                if query:
                    statement = statement.where(or_(StaffAccount.full_name.icontains(query, autoescape=True),
                                                    StaffAccount.email.icontains(query, autoescape=True)))
                total = db.scalar(select(func.count()).select_from(statement.subquery()))
                rows = db.execute(statement.order_by(StaffAccount.full_name, StaffAccount.email).offset(offset).limit(limit)).mappings()
                return {"snapshot": None, "total": total, "states": [], "districts": [], "role_counts": role_counts,
                        "officers": [
                            {"name": row["name"], "email": row["email"], "active": row["active"], "role_title": row["role_title"],
                             **{key: (row["territory"] or {}).get(key) for key in ("state_name", "district_name", "subdistrict_name")}}
                            for row in rows
                        ]}
        if principal.role_code != "main_admin" and not (principal.directory_officer or principal.territory_codes):
            raise HTTPException(403, "Territory directory access required.")
        return directory_page(
            principal.directory_officer, role, state, district, q, offset, limit,
            assigned_territory=principal.territory_codes if principal.role_code != "main_admin" else None,
        )

    def require_main_admin(principal: Principal) -> None:
        if principal.account_kind != "staff" or principal.role_code != "main_admin":
            raise HTTPException(403, "Main Administrator access required.")

    def sample_applications_in_scope(principal: Principal) -> list[dict]:
        records = demo_applications()
        if principal.demo_applicant:
            own = records.get(principal.email)
            return [own] if own else []
        if principal.account_kind == "staff" and principal.role_code == "main_admin":
            return list(records.values())
        if principal.territory_codes:
            return [record for record in records.values() if matches_territory(principal.territory_codes, record)]
        officer = principal.directory_officer
        if officer and principal.role_code == "field_officer":
            return [record for record in records.values() if record["subdistrict_code"] == officer.subdistrict_code]
        if officer and principal.role_code in {"district_admin", "state_admin"}:
            return [record for record in records.values()
                    if record["state_code"] == officer.state_code
                    and (officer.district_code is None or record["district_code"] == officer.district_code)
                    and within_approval_limit(principal.role_code, record["amount"])]
        if principal.role_code == "admin_department":
            return []
        raise HTTPException(403, "Application territory access required.")

    @router.get("/workspace-summary")
    def workspace_summary(principal: Annotated[Principal, signed_in], response: Response):
        if principal.account_kind != "staff":
            raise HTTPException(403, "Staff access required.")
        response.headers["Cache-Control"] = "no-store"
        counts = {key: 0 for key in ("received", "pending", "on_courier", "on_inspection", "done", "approved")}
        stages = APPLICATION_STAGES
        for record in sample_applications_in_scope(principal):
            counts["received"] += 1
            counts[stages[record["status"]]] += 1
            if record["status"] == "approved":
                counts["approved"] += 1
        if principal.directory_officer is None:
            with Session(engine) as db:
                stage_status = case((open_inspection(), "on_inspection"), else_=LoanApplication.status)
                query = select(stage_status, func.count()).where(LoanApplication.status != "draft").group_by(stage_status)
                if principal.territory_codes:
                    query = query.where(*application_territory_conditions(principal.territory_codes))
                elif principal.role_code != "main_admin":
                    query = query.where(review_scope(principal.role_code))
                for status, total in db.execute(query):
                    counts["received"] += total
                    if status in stages:
                        counts[stages[status]] += total
                    if status == "approved":
                        counts["approved"] += total
        return counts

    @router.post("/applicant-feedback", status_code=201)
    def submit_feedback(data: FeedbackRequest, principal: Annotated[Principal, signed_in]):
        if principal.account_kind != "applicant":
            raise HTTPException(403, "Applicant access required.")
        with workspace_records(settings.workspace_records_path) as db:
            result = db.execute(
                "INSERT INTO feedback (sample, name, email, rating, message) VALUES (?, ?, ?, ?, ?)",
                (principal.demo_applicant, principal.full_name, principal.email, data.rating, data.message),
            )
            db.executemany("INSERT INTO feedback_ratings (feedback_id, category, rating) VALUES (?, ?, ?)", [
                (result.lastrowid, category, getattr(data, category)) for category in FEEDBACK_RATINGS
                if getattr(data, category) is not None
            ])
        return {"saved": True}

    @router.get("/applicant-feedback")
    def list_feedback(
        principal: Annotated[Principal, signed_in],
        response: Response,
        offset: Annotated[int, Query(ge=0)] = 0,
    ):
        require_main_admin(principal)
        response.headers["Cache-Control"] = "no-store"
        with workspace_records(settings.workspace_records_path) as db:
            scope = int(principal.directory_officer is not None)
            total = db.execute("SELECT COUNT(*) FROM feedback WHERE sample >= ?", (scope,)).fetchone()[0]
            rows = db.execute(
                "SELECT id, name, email, rating, message, created_at, sample FROM feedback "
                "WHERE sample >= ? ORDER BY id DESC LIMIT 25 OFFSET ?", (scope, offset),
            ).fetchall()
            overall = db.execute(
                "SELECT AVG(rating) AS average, COUNT(DISTINCT email) AS people FROM feedback WHERE sample >= ?", (scope,),
            ).fetchone()
            categories = db.execute(
                "SELECT r.category, AVG(r.rating) AS average, COUNT(DISTINCT f.email) AS people "
                "FROM feedback_ratings r JOIN feedback f ON f.id = r.feedback_id WHERE f.sample >= ? GROUP BY r.category", (scope,),
            )
            ratings = {"rating": dict(overall), **{row["category"]: {"average": row["average"], "people": row["people"]}
                                                  for row in categories}}
            feedback = []
            for row in rows:
                scores = db.execute("SELECT category, rating FROM feedback_ratings WHERE feedback_id = ?", (row["id"],))
                feedback.append({**dict(row), **{score["category"]: score["rating"] for score in scores}})
            sample_raters = db.execute("SELECT COUNT(DISTINCT email) FROM feedback WHERE sample = 1").fetchone()[0]
            return {"total": total, "sample_raters": sample_raters, "ratings": ratings, "feedback": feedback}

    @router.get("/staff-members")
    def list_members(principal: Annotated[Principal, signed_in], response: Response):
        require_main_admin(principal)
        response.headers["Cache-Control"] = "no-store"
        snapshot, _ = load_directory()
        with workspace_records(settings.workspace_records_path) as db:
            rows = db.execute(
                "SELECT id, name, email, mobile, role, state, district, subdistrict "
                "FROM members WHERE sample = ? ORDER BY id DESC",
                (principal.directory_officer is not None,),
            )
            return {
                "members": [dict(row) for row in rows],
                "states": snapshot["states"], "districts": snapshot["districts"], "subdistricts": snapshot["subdistricts"],
            }

    @router.post("/staff-members", status_code=201)
    def add_member(data: MemberRequest, principal: Annotated[Principal, signed_in]):
        require_main_admin(principal)
        snapshot, _ = load_directory()
        state = next((row for row in snapshot["states"] if row[0] == data.state), None)
        district = next((row for row in snapshot["districts"] if row[:2] == [data.district, data.state]), None)
        subdistrict = next((row for row in snapshot["subdistricts"] if row[:3] == [data.subdistrict, data.district, data.state]), None)
        valid_territory = state and (
            (data.role == "state_admin" and state[2] == "S" and data.district is None and data.subdistrict is None)
            or (data.role == "district_admin" and district and data.subdistrict is None)
            or (data.role == "field_officer" and district and subdistrict)
        )
        if not valid_territory:
            raise HTTPException(422, "Select a valid territory for the member's role.")
        try:
            with workspace_records(settings.workspace_records_path) as db:
                db.execute(
                    "INSERT INTO members (sample, name, email, mobile, role, state, district, subdistrict) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (principal.directory_officer is not None, data.name, str(data.email).lower(), data.mobile, data.role,
                     state[1], district[2] if district else None, subdistrict[3] if subdistrict else None),
                )
        except LocalIntegrityError:
            raise HTTPException(409, "A member profile already uses this email.") from None
        return {"saved": True}

    @router.get("/demo-applications")
    def list_demo_applications(
        principal: Annotated[Principal, signed_in],
        response: Response,
        offset: Annotated[int, Query(ge=0)] = 0,
        limit: Annotated[int, Query(ge=1, le=100)] = 25,
        stage: ApplicationStage = "received",
    ):
        response.headers["Cache-Control"] = "no-store"
        visible = sample_applications_in_scope(principal)
        if stage == "approved":
            visible = [record for record in visible if record["status"] == "approved"]
        elif stage != "received":
            visible = [record for record in visible if APPLICATION_STAGES.get(record["status"]) == stage]
        return {"total": len(visible), "applications": [
            {**record, "review_role": review_authority(record["amount"])}
            for record in visible[offset:offset + limit]
        ]}

    @router.get("/applicant-directory")
    def applicant_directory(
        principal: Annotated[Principal, signed_in],
        response: Response,
        state: Annotated[int | None, Query(ge=1)] = None,
        district: Annotated[int | None, Query(ge=1)] = None,
        q: Annotated[str, Query(max_length=120)] = "",
        offset: Annotated[int, Query(ge=0)] = 0,
        limit: Annotated[int, Query(ge=1, le=100)] = 25,
        source: Literal["demo", "live"] = "demo",
    ):
        if principal.account_kind != "staff" or principal.role_code != "main_admin":
            raise HTTPException(403, "Main Administrator access required.")
        response.headers["Cache-Control"] = "no-store"
        if source == "demo":
            return applicant_directory_page(state, district, q, offset, limit)
        if principal.directory_officer is not None:
            raise HTTPException(403, "Main Administrator access required.")
        with Session(engine) as db:
            statement = select(ApplicantAccount.full_name.label("name"), ApplicantAccount.email,
                               ApplicantAccount.mobile, ApplicantAccount.consent_at.label("registered_at"))
            query = q.strip()
            if query:
                statement = statement.where(or_(ApplicantAccount.full_name.icontains(query, autoescape=True),
                                                ApplicantAccount.email.icontains(query, autoescape=True),
                                                ApplicantAccount.mobile.icontains(query, autoescape=True)))
            total = db.scalar(select(func.count()).select_from(statement.subquery()))
            rows = db.execute(statement.order_by(ApplicantAccount.full_name, ApplicantAccount.email).offset(offset).limit(limit)).mappings()
            return {"snapshot": None, "total": total, "states": [], "districts": [],
                    "applicants": [dict(row) for row in rows]}

    @router.post("/document-requirements/preview")
    def preview_document_requirements(data: DocumentRequirementPreviewRequest, principal: Annotated[Principal, authenticated]):
        if principal.account_kind != "applicant" or principal.role_code != "applicant":
            raise HTTPException(403, "Applicant access required.")
        context = validate_document_context(data.loan_category, data.context)
        with Session(engine) as db:
            requirements = category_requirements(load_policies(db, data.loan_category), data.loan_category,
                                                 data.employment_type, context)
        return {"rule_set_version": RULE_SET_VERSION, "requirements": [
            item for item in requirements if item["classification"] != "not_applicable"
        ]}

    @router.get("/workspaces/applicant")
    def applicant_workspace(principal: Annotated[Principal, authenticated]):
        if principal.account_kind != "applicant" or principal.role_code != "applicant":
            raise HTTPException(403, "Applicant workspace access required.")
        return {"workspace": "applicant", "message": "Applicant sign-in is active."}

    @router.get("/application-locations")
    def application_locations():
        snapshot, _ = load_directory()
        return {key: snapshot[key] for key in ("states", "districts", "subdistricts")}

    @router.post("/applications", response_model=PublicLoanApplication, status_code=201)
    def submit_application(data: LoanApplicationRequest, principal: Annotated[Principal, authenticated]):
        if principal.account_kind != "applicant" or principal.role_code != "applicant":
            raise HTTPException(403, "Applicant access required.")
        context = validate_document_context(data.loan_category, data.document_context)
        if data.subdistrict_code is not None:
            snapshot, _ = load_directory()
            location = next((row for row in snapshot["subdistricts"] if row[0] == data.subdistrict_code), None)
            if location is None:
                raise HTTPException(422, "Select a valid mandal or subdistrict.")
            subdistrict, district, state, subdistrict_name = location
            context["territory"] = {
                "state_code": state, "district_code": district, "subdistrict_code": subdistrict,
                "state_name": next(name for code, name, _ in snapshot["states"] if code == state),
                "district_name": next(name for code, _, name in snapshot["districts"] if code == district),
                "subdistrict_name": subdistrict_name,
            }
        with Session(engine) as db, db.begin():
            application = LoanApplication(
                id=str(uuid4()), applicant_id=principal.account_id, loan_category=data.loan_category,
                requested_amount=data.requested_amount, tenure_months=data.tenure_months,
                purpose=data.purpose, monthly_income=data.monthly_income,
                employment_type=data.employment_type,
                document_context=context,
                consent_at=datetime.now(timezone.utc), status="draft",
            )
            db.add(application)
            db.flush()
            db.refresh(application)
            return PublicLoanApplication.model_validate(application)

    @router.post("/applications/{application_id}/submit", response_model=PublicLoanApplication)
    def finalize_application(application_id: str, principal: Annotated[Principal, authenticated]):
        if principal.account_kind != "applicant":
            raise HTTPException(403, "Applicant access required.")
        with Session(engine) as db, db.begin():
            application = db.scalar(select(LoanApplication).where(LoanApplication.id == application_id).with_for_update())
            if application is None or application.applicant_id != principal.account_id:
                raise HTTPException(404, "Application not found.")
            if application.status != "draft":
                raise HTTPException(409, "This application has already been submitted or closed.")
            requirements = category_requirements(load_policies(db, application.loan_category), application.loan_category,
                                                 application.employment_type, application.document_context or {})
            mandatory = {item["id"]: item["label"] for item in requirements if item["classification"] == "mandatory"}
            documents = list(db.scalars(select(ApplicationDocument).where(
                ApplicationDocument.application_id == application.id,
                ApplicationDocument.uploaded_by_staff_id.is_(None))))
            latest = {}
            for document in documents:
                previous = latest.get(document.document_type)
                if previous is None or document.version_number > previous.version_number:
                    latest[document.document_type] = document
            missing = [label for proof, label in mandatory.items() if proof not in latest]
            if missing:
                raise HTTPException(409, "Add the mandatory proofs before submitting: " + ", ".join(missing))
            application.status = "submitted"
            application.updated_at = datetime.now(timezone.utc)
            db.add(LoanApplicationEvent(application_id=application.id, event_type="submitted", actor_kind="applicant",
                                        actor_id=principal.account_id, actor_name=principal.full_name,
                                        actor_role="Applicant", to_status="submitted"))
            db.flush()
            return PublicLoanApplication.model_validate(application)

    @router.get("/applications/mine", response_model=list[PublicLoanApplication])
    def my_applications(principal: Annotated[Principal, authenticated]):
        if principal.account_kind != "applicant" or principal.role_code != "applicant":
            raise HTTPException(403, "Applicant access required.")
        with Session(engine) as db:
            rows = db.scalars(
                select(LoanApplication).where(LoanApplication.applicant_id == principal.account_id)
                .order_by(LoanApplication.created_at.desc()).limit(100)
            )
            return [PublicLoanApplication.model_validate(row) for row in rows]

    @router.get("/workspaces/staff")
    def staff_workspace(principal: Annotated[Principal, authenticated]):
        if principal.account_kind != "staff" or principal.role_code == "applicant":
            raise HTTPException(403, "Staff workspace access required.")
        return {"workspace": "staff", "role": principal.role_title, "message": "Staff sign-in is active."}

    @router.get("/applications/queue", response_model=list[QueueLoanApplication])
    def application_queue(
        principal: Annotated[Principal, authenticated],
        offset: Annotated[int, Query(ge=0)] = 0,
        limit: Annotated[int, Query(ge=1, le=100)] = 100,
        stage: ApplicationStage = "received",
    ):
        if principal.account_kind != "staff" or principal.role_code == "applicant":
            raise HTTPException(403, "Staff access required.")
        with Session(engine) as db:
            query = (
                select(LoanApplication, ApplicantAccount.full_name, ApplicantAccount.email)
                .join(ApplicantAccount, ApplicantAccount.id == LoanApplication.applicant_id)
                .outerjoin(StaffAccount, StaffAccount.id == LoanApplication.assigned_staff_id)
                .add_columns(StaffAccount.full_name, StaffAccount.role_code)
                .where(LoanApplication.status != "draft")
            )
            if principal.territory_codes:
                query = query.where(*application_territory_conditions(principal.territory_codes))
            elif principal.role_code != "main_admin":
                query = query.where(
                    LoanApplication.status != "cancelled",
                    review_scope(principal.role_code),
                    or_(LoanApplication.assigned_staff_id.is_(None),
                        LoanApplication.assigned_staff_id == principal.account_id,
                        StaffAccount.role_code != principal.role_code),
                )
            if stage == "approved":
                query = query.where(LoanApplication.status == "approved")
            elif stage == "on_inspection":
                query = query.where(open_inspection())
            elif stage != "received":
                query = query.where(~open_inspection(), LoanApplication.status.in_(
                    [status for status, bucket in APPLICATION_STAGES.items() if bucket == stage],
                ))
            rows = db.execute(query.order_by(LoanApplication.created_at.desc(), LoanApplication.id.desc())
                              .offset(offset).limit(limit))
            return [
                QueueLoanApplication(
                    **PublicLoanApplication.model_validate(application).model_dump(exclude={"review_role", "physical_verification"}),
                    applicant_name=full_name, applicant_email=email,
                    assigned_staff_name=assigned_staff_name,
                    assigned_to_me=application.assigned_staff_id == principal.account_id,
                    can_take_review=application.status != "approved" and may_review(principal, application) and application.assigned_staff_id is None,
                )
                for application, full_name, email, assigned_staff_name, assigned_role in rows
            ]

    @router.post("/applications/{application_id}/assign-to-me", response_model=QueueLoanApplication)
    def assign_application_to_me(application_id: str, principal: Annotated[Principal, authenticated]):
        if principal.account_kind != "staff" or principal.role_code == "applicant":
            raise HTTPException(403, "Staff access required.")
        with Session(engine) as db, db.begin():
            application = db.scalar(
                select(LoanApplication).where(LoanApplication.id == application_id).with_for_update()
            )
            if application is None:
                raise HTTPException(404, "Application not found.")
            if application.status == "approved" or not may_review(principal, application):
                raise HTTPException(403, "This review belongs to a different authority or is closed.")
            if application.assigned_staff_id != principal.account_id:
                if application.assigned_staff_id is not None:
                    raise HTTPException(409, "This application is already assigned to another staff member.")
                application.assigned_staff_id = principal.account_id
                application.assigned_at = datetime.now(timezone.utc)
                db.add(LoanApplicationEvent(
                    application_id=application.id, event_type="assigned", actor_kind="staff",
                    actor_id=principal.account_id, actor_name=principal.full_name, actor_role=principal.role_title,
                    to_status=application.status,
                ))
            applicant = db.get(ApplicantAccount, application.applicant_id)
            assert applicant is not None
            return QueueLoanApplication(
                **PublicLoanApplication.model_validate(application).model_dump(exclude={"review_role", "physical_verification"}),
                applicant_name=applicant.full_name, applicant_email=applicant.email,
                assigned_staff_name=principal.full_name, assigned_to_me=True,
            )

    @router.patch("/applications/{application_id}/status", response_model=QueueLoanApplication)
    def update_application_status(
        application_id: str, data: LoanApplicationStatusRequest,
        principal: Annotated[Principal, authenticated],
    ):
        if principal.account_kind != "staff" or principal.role_code == "applicant":
            raise HTTPException(403, "Staff access required.")
        with Session(engine) as db, db.begin():
            row = db.execute(
                select(LoanApplication, ApplicantAccount.full_name, ApplicantAccount.email)
                .join(ApplicantAccount, ApplicantAccount.id == LoanApplication.applicant_id)
                .where(LoanApplication.id == application_id).with_for_update()
            ).first()
            if row is None:
                raise HTTPException(404, "Application not found.")
            application, full_name, email = row
            if not may_review(principal, application):
                raise HTTPException(403, "This review belongs to a different authority or is closed.")
            if application.assigned_staff_id != principal.account_id:
                raise HTTPException(409, "Assign this application to yourself before updating its review status.")
            transitions = {
                "submitted": {"in_review", "information_requested"},
                "in_review": {"information_requested", "review_completed"},
                "information_requested": {"in_review", "review_completed"},
                "review_completed": {"approved", "rejected"},
                "approved": set(),
                "rejected": set(),
            }
            if data.status not in transitions[application.status]:
                raise HTTPException(409, "That application status transition is not allowed.")
            reason = data.reason.strip() if data.reason else ""
            if data.status == "rejected" and len(reason) < 10:
                raise HTTPException(422, "Give a clear reason of at least 10 characters for the applicant.")
            if data.status in {"review_completed", "approved"}:
                requirements = category_requirements(load_policies(db, application.loan_category), application.loan_category,
                                                     application.employment_type, application.document_context or {})
                mandatory = {item["id"]: item["label"] for item in requirements if item["classification"] == "mandatory"}
                documents = list(db.scalars(select(ApplicationDocument).where(
                    ApplicationDocument.application_id == application.id,
                    ApplicationDocument.uploaded_by_staff_id.is_(None))))
                latest = {}
                for document in documents:
                    previous = latest.get(document.document_type)
                    if previous is None or document.version_number > previous.version_number:
                        latest[document.document_type] = document
                missing = [label for proof, label in mandatory.items()
                           if proof not in latest or latest[proof].review_status == "rejected"]
                if missing:
                    raise HTTPException(409, "Please add the mandatory proofs before completing this application: " + ", ".join(missing))
            if data.status in {"review_completed", "approved", "rejected"} and application.inspection_officer_id and not application.inspection_completed_at:
                raise HTTPException(409, "The assigned field inspection is still open.")
            previous_status = application.status
            application.status = data.status
            if data.status == "rejected":
                application.rejection_reason = reason
            application.updated_at = datetime.now(timezone.utc)
            db.add(LoanApplicationEvent(
                application_id=application.id, event_type="status_changed", actor_kind="staff",
                actor_id=principal.account_id, actor_name=principal.full_name, actor_role=principal.role_title,
                from_status=previous_status, to_status=data.status, note=reason if data.status == "rejected" else None,
            ))
            db.flush()
            return QueueLoanApplication(
                **PublicLoanApplication.model_validate(application).model_dump(exclude={"review_role", "physical_verification"}),
                applicant_name=full_name, applicant_email=email,
                assigned_staff_name=principal.full_name, assigned_to_me=True,
            )

    @router.post("/applications/{application_id}/cancel", response_model=PublicLoanApplication)
    def cancel_application(application_id: str, principal: Annotated[Principal, authenticated]):
        if principal.account_kind != "applicant" or principal.role_code != "applicant":
            raise HTTPException(403, "Applicant access required.")
        with Session(engine) as db, db.begin():
            application = db.scalar(
                select(LoanApplication).where(LoanApplication.id == application_id).with_for_update()
            )
            if application is None or application.applicant_id != principal.account_id:
                raise HTTPException(404, "Application not found.")
            if application.status in {"review_completed", "approved", "rejected", "cancelled"}:
                raise HTTPException(409, "This application can no longer be cancelled.")
            previous_status = application.status
            application.status = "cancelled"
            application.updated_at = datetime.now(timezone.utc)
            db.add(LoanApplicationEvent(
                application_id=application.id, event_type="status_changed", actor_kind="applicant",
                actor_id=principal.account_id, actor_name=principal.full_name, actor_role="Applicant",
                from_status=previous_status, to_status="cancelled",
            ))
            db.flush()
            return PublicLoanApplication.model_validate(application)

    @router.get("/applications/{application_id}/events", response_model=list[LoanApplicationEventView])
    def application_events(application_id: str, principal: Annotated[Principal, authenticated]):
        with Session(engine) as db:
            application = db.get(LoanApplication, application_id)
            if application is None:
                raise HTTPException(404, "Application not found.")
            if principal.account_kind == "applicant" and application.applicant_id != principal.account_id:
                raise HTTPException(404, "Application not found.")
            if principal.account_kind == "staff" and principal.role_code != "main_admin":
                scope = principal.territory_codes
                visible = matches_territory(scope, (application.document_context or {}).get("territory") or {}) if scope else may_access_review(principal, application)
                if not visible:
                    raise HTTPException(404, "Application not found.")
            rows = db.scalars(
                select(LoanApplicationEvent).where(LoanApplicationEvent.application_id == application_id)
                .order_by(LoanApplicationEvent.created_at.asc(), LoanApplicationEvent.id.asc())
            )
            return [LoanApplicationEventView.model_validate(row) for row in rows]

    @router.post("/applications/{application_id}/assessment")
    def application_assessment(application_id: str, principal: Annotated[Principal, authenticated]):
        if principal.account_kind != "staff":
            raise HTTPException(403, "Staff access required.")
        with Session(engine) as db:
            application = db.get(LoanApplication, application_id)
            if application is None or not may_access_review(principal, application):
                raise HTTPException(404, "Application not found.")
            result = build_application_assessment(db, application, include_report=True)
            record = EligibilityAssessment(
                id=str(uuid4()), application_id=application.id,
                rule_set_version=result["rule_set_version"], result=result["result"],
                checks={key: result[key] for key in ("checks", "fired_rules", "missing_information", "bayesian_risk", "credimate_report")},
                assessed_by_staff_id=principal.account_id,
                assessed_by_name=principal.full_name,
            )
            db.add(record)
            db.commit()
            result["id"] = record.id
            result["created_at"] = record.created_at.isoformat()
            result["assessed_by_name"] = record.assessed_by_name
            return result

    @router.post("/applications/{application_id}/assessment/what-if")
    def application_assessment_what_if(
        application_id: str, data: WhatIfAssessmentRequest,
        principal: Annotated[Principal, authenticated],
    ):
        if principal.account_kind != "staff":
            raise HTTPException(403, "Staff access required.")
        with Session(engine) as db:
            application = db.get(LoanApplication, application_id)
            if application is None or not may_access_review(principal, application):
                raise HTTPException(404, "Application not found.")
            evidence = {
                key: value for key, value in {
                    "emi_burden_band": data.emi_burden_band,
                    "credit_history": data.credit_history,
                    "bank_cashflow": data.bank_cashflow,
                }.items() if value is not None
            }
            if data.monthly_income is None and not evidence:
                raise HTTPException(422, "Provide at least one what-if value.")
            baseline = build_application_assessment(db, application)
            scenario = build_application_assessment(db, application, data.monthly_income, evidence or None)
            return {"baseline": baseline, "scenario": scenario, "saved": False}

    @router.get("/applications/{application_id}/assessment-history")
    def application_assessment_history(application_id: str, principal: Annotated[Principal, authenticated]):
        if principal.account_kind != "staff":
            raise HTTPException(403, "Staff access required.")
        with Session(engine) as db:
            application = db.get(LoanApplication, application_id)
            if application is None or not may_access_review(principal, application):
                raise HTTPException(404, "Application not found.")
            rows = db.scalars(
                select(EligibilityAssessment)
                .where(EligibilityAssessment.application_id == application_id)
                .order_by(EligibilityAssessment.created_at.desc(), EligibilityAssessment.id.desc())
                .limit(20)
            )
            return [{"id": row.id, "rule_set_version": row.rule_set_version,
                     "result": row.result, "checks": row.checks,
                     "credimate_report": row.checks.get("credimate_report") if isinstance(row.checks, dict) else None,
                     "assessed_by_name": row.assessed_by_name,
                     "created_at": row.created_at} for row in rows]

    @router.get("/review-policies")
    def list_review_policies(principal: Annotated[Principal, authenticated]):
        if principal.account_kind != "staff" or principal.role_code != "main_admin":
            raise HTTPException(403, "Main Administrator access required.")
        with Session(engine) as db:
            return [{"loan_category": item.loan_category,
                     "minimum_monthly_income": item.minimum_monthly_income,
                     "version": item.version, "updated_at": item.updated_at}
                    for item in db.scalars(select(ReviewPolicy).order_by(ReviewPolicy.loan_category))]

    @router.put("/review-policies/{loan_category}")
    def set_review_policy(loan_category: str, data: dict, principal: Annotated[Principal, authenticated]):
        categories = {"personal", "home", "education", "vehicle", "business", "agriculture", "medical"}
        if principal.account_kind != "staff" or principal.role_code != "main_admin":
            raise HTTPException(403, "Main Administrator access required.")
        amount = data.get("minimum_monthly_income")
        if loan_category not in categories or type(amount) is not int or not 0 <= amount <= 100_000_000:
            raise HTTPException(422, "Provide a supported loan category and monthly income threshold.")
        with Session(engine) as db:
            policy = db.get(ReviewPolicy, loan_category)
            if policy is None:
                policy = ReviewPolicy(loan_category=loan_category, minimum_monthly_income=amount,
                                      updated_by_staff_id=principal.account_id)
                db.add(policy)
            else:
                policy.minimum_monthly_income = amount
                policy.version += 1
                policy.updated_by_staff_id = principal.account_id
            db.commit()
            db.refresh(policy)
            return {"loan_category": policy.loan_category,
                    "minimum_monthly_income": policy.minimum_monthly_income,
                    "version": policy.version, "updated_at": policy.updated_at}

    @router.get("/document-requirement-policies/{loan_category}")
    def list_document_requirement_policies(loan_category: str, principal: Annotated[Principal, authenticated]):
        categories = set(PURPOSE_OPTIONS)
        if principal.account_kind != "staff" or principal.role_code != "main_admin":
            raise HTTPException(403, "Main Administrator access required.")
        if loan_category not in categories:
            raise HTTPException(404, "Loan category not found.")
        catalog = document_requirement_catalog(loan_category)
        with Session(engine) as db:
            rows = load_policies(db, loan_category)
            policies = {p.document_type: p.classification for p in rows}
            catalog.extend({"id": p.document_type, "label": p.custom_label, "custom": True,
                            "default_classification": "mandatory"} for p in rows if p.custom_label)
        for item in catalog:
            item["override_classification"] = policies.get(item["id"])
            item["effective_classification"] = policies.get(item["id"]) or item["default_classification"]
        return catalog

    @router.post("/document-requirement-policies/{loan_category}", status_code=201)
    def add_custom_proof(loan_category: str, data: CustomProofRequest, principal: Annotated[Principal, authenticated]):
        require_main_admin(principal)
        if loan_category not in PURPOSE_OPTIONS:
            raise HTTPException(404, "Loan category not found.")
        normalized = " ".join(data.label.split()).casefold()
        if any(item["label"].casefold() == normalized for item in document_requirement_catalog(loan_category)):
            raise HTTPException(409, "A proof with this name already exists.")
        key = "custom_" + sha256(normalized.encode()).hexdigest()[:40]
        with Session(engine) as db, db.begin():
            db.add(DocumentRequirementPolicy(loan_category=loan_category, document_type=key, custom_label=data.label,
                   classification=data.classification, updated_by_staff_id=principal.account_id))
            try:
                db.flush()
            except IntegrityError as exc:
                raise HTTPException(409, "A proof with this name already exists.") from exc
        return {"id": key}

    @router.put("/document-requirement-policies/{loan_category}/{document_type}")
    def set_document_requirement_policy(
        loan_category: str, document_type: str, data: DocumentRequirementPolicyRequest,
        principal: Annotated[Principal, authenticated],
    ):
        if principal.account_kind != "staff" or principal.role_code != "main_admin":
            raise HTTPException(403, "Main Administrator access required.")
        catalog_ids = {item["id"] for item in document_requirement_catalog(loan_category)}
        if loan_category not in PURPOSE_OPTIONS:
            raise HTTPException(404, "Proof type not found for this loan category.")
        with Session(engine) as db:
            policy = db.get(DocumentRequirementPolicy, (loan_category, document_type))
            if policy is None:
                if document_type not in catalog_ids:
                    raise HTTPException(404, "Unknown proof type.")
                policy = DocumentRequirementPolicy(
                    loan_category=loan_category, document_type=document_type,
                    classification=data.classification, updated_by_staff_id=principal.account_id,
                )
                db.add(policy)
            else:
                policy.classification = data.classification
                policy.version += 1
                policy.updated_by_staff_id = principal.account_id
            db.commit()
            db.refresh(policy)
            return {"loan_category": policy.loan_category, "document_type": policy.document_type,
                    "classification": policy.classification, "version": policy.version,
                    "updated_at": policy.updated_at}

    @router.delete("/document-requirement-policies/{loan_category}/{document_type}", status_code=204)
    def reset_document_requirement_policy(
        loan_category: str, document_type: str, principal: Annotated[Principal, authenticated],
    ):
        if principal.account_kind != "staff" or principal.role_code != "main_admin":
            raise HTTPException(403, "Main Administrator access required.")
        with Session(engine) as db, db.begin():
            policy = db.get(DocumentRequirementPolicy, (loan_category, document_type))
            if policy:
                db.delete(policy)
        return Response(status_code=204)

    def inspection_case(db, application_id, principal, *, lock=False):
        query = select(LoanApplication).where(LoanApplication.id == application_id)
        application = db.scalar(query.with_for_update() if lock else query)
        if application is None or not may_inspect(principal, application):
            raise HTTPException(404, "Application not found.")
        return application

    def can_assign_inspection(principal, application):
        scope = principal.territory_codes or {}
        return (principal.role_code == "district_admin" and scope.get("district_code")
                and matches_territory(scope, application.document_context.get("territory") or {})
                and application.status not in {"approved", "rejected", "review_completed", "cancelled"}
                and not application.inspection_completed_at)

    def eligible_inspectors(db, application):
        location = application.document_context.get("territory") or {}
        officers = db.scalars(select(StaffAccount).where(StaffAccount.active.is_(True),
                              StaffAccount.role_code == "field_officer").order_by(StaffAccount.full_name))
        return [officer for officer in officers if (officer.territory or {}).get("district_code")
                and matches_territory(officer.territory, location)]

    @router.get("/applications/{application_id}/inspection")
    def get_inspection(application_id: str, principal: Annotated[Principal, authenticated]):
        with Session(engine) as db:
            case = inspection_case(db, application_id, principal)
            assigned = db.get(StaffAccount, case.inspection_officer_id) if case.inspection_officer_id else None
            return {"officer": assigned.full_name if assigned else None, "officer_id": case.inspection_officer_id,
                    "completed_at": case.inspection_completed_at, "findings": case.inspection_findings,
                    "can_submit": can_submit_inspection(principal, case),
                    "can_assign": bool(can_assign_inspection(principal, case)),
                    "officers": [{"id": o.id, "name": o.full_name} for o in eligible_inspectors(db, case)]
                                if can_assign_inspection(principal, case) else []}

    @router.put("/applications/{application_id}/inspection", status_code=204)
    def assign_inspection(application_id: str, data: InspectionAssignment, principal: Annotated[Principal, authenticated]):
        with Session(engine) as db, db.begin():
            case = inspection_case(db, application_id, principal, lock=True)
            if not can_assign_inspection(principal, case):
                raise HTTPException(403, "Only the responsible district officer can assign this inspection.")
            if data.officer_id not in {o.id for o in eligible_inspectors(db, case)}:
                raise HTTPException(422, "Choose an active field officer for the application location.")
            case.inspection_officer_id = data.officer_id
            case.inspection_assigned_by = principal.account_id
        return Response(status_code=204)

    @router.post("/applications/{application_id}/inspection/complete", status_code=204)
    def complete_inspection(application_id: str, data: InspectionReport, principal: Annotated[Principal, authenticated]):
        with Session(engine) as db, db.begin():
            case = inspection_case(db, application_id, principal, lock=True)
            if not can_submit_inspection(principal, case):
                raise HTTPException(403, "An open inspection assigned to you is required.")
            if not db.scalar(select(ApplicationDocument.id).where(ApplicationDocument.application_id == case.id,
                             ApplicationDocument.uploaded_by_staff_id == principal.account_id).limit(1)):
                raise HTTPException(409, "Upload your field evidence before completing the inspection.")
            case.inspection_completed_at = datetime.now(timezone.utc)
            case.inspection_findings = data.findings
        return Response(status_code=204)

    @router.get("/applications/{application_id}/documents", response_model=list[ApplicationDocumentView])
    def list_application_documents(application_id: str, principal: Annotated[Principal, authenticated]):
        with Session(engine) as db:
            application = db.get(LoanApplication, application_id)
            if application is None:
                raise HTTPException(404, "Application not found.")
            if principal.account_kind == "applicant" and application.applicant_id != principal.account_id:
                raise HTTPException(404, "Application not found.")
            if principal.account_kind == "staff" and not may_inspect(principal, application):
                raise HTTPException(404, "Application not found.")
            rows = db.scalars(
                select(ApplicationDocument).where(ApplicationDocument.application_id == application_id)
                .order_by(ApplicationDocument.created_at.asc(), ApplicationDocument.id.asc())
            )
            return [ApplicationDocumentView.model_validate(row) for row in rows]

    @router.get(
        "/applications/{application_id}/document-review-history",
        response_model=list[ApplicationDocumentReviewEventView],
    )
    def application_document_review_history(application_id: str, principal: Annotated[Principal, authenticated]):
        with Session(engine) as db:
            application = db.get(LoanApplication, application_id)
            if application is None:
                raise HTTPException(404, "Application not found.")
            if principal.account_kind == "applicant" and application.applicant_id != principal.account_id:
                raise HTTPException(404, "Application not found.")
            if principal.account_kind == "staff" and not may_access_review(principal, application):
                raise HTTPException(404, "Application not found.")
            rows = db.scalars(
                select(ApplicationDocumentReviewEvent)
                .join(ApplicationDocument, ApplicationDocument.id == ApplicationDocumentReviewEvent.document_id)
                .where(ApplicationDocument.application_id == application_id)
                .order_by(ApplicationDocumentReviewEvent.created_at.asc(), ApplicationDocumentReviewEvent.id.asc())
            )
            return [ApplicationDocumentReviewEventView.model_validate(row) for row in rows]

    @router.get("/applications/{application_id}/document-requirements")
    def application_document_requirements(application_id: str, principal: Annotated[Principal, authenticated]):
        with Session(engine) as db:
            application = db.get(LoanApplication, application_id)
            if application is None:
                raise HTTPException(404, "Application not found.")
            if principal.account_kind == "applicant" and application.applicant_id != principal.account_id:
                raise HTTPException(404, "Application not found.")
            if principal.account_kind == "staff" and not may_access_review(principal, application):
                raise HTTPException(404, "Application not found.")
            requirements = category_requirements(load_policies(db, application.loan_category), application.loan_category,
                                                 application.employment_type, application.document_context)
            return {"rule_set_version": RULE_SET_VERSION, "requirements": [
                item for item in requirements if item["classification"] != "not_applicable"
            ]}

    @router.post("/applications/{application_id}/documents", response_model=ApplicationDocumentView, status_code=201)
    async def upload_application_document(
        application_id: str, request: Request,
        principal: Annotated[Principal, authenticated],
    ):
        max_bytes = 10 * 1024 * 1024
        max_documents = 30
        document_type = request.headers.get("x-document-type", "").strip()
        raw_name = request.headers.get("x-document-name", "")
        from urllib.parse import unquote

        filename = Path(unquote(raw_name).replace("\\", "/")).name.strip()
        if not filename or len(filename) > 255 or any(ord(char) < 32 for char in filename):
            raise HTTPException(400, "Choose a valid document filename.")
        extension = Path(filename).suffix.lower()
        content_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
        expected_types = {".pdf": "application/pdf", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
        if extension not in expected_types or expected_types[extension] != content_type:
            raise HTTPException(415, "Upload a PDF, JPG or PNG document.")
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > max_bytes:
            raise HTTPException(413, "Each document must be 10 MB or smaller.")
        content = bytearray()
        async for chunk in request.stream():
            if len(content) + len(chunk) > max_bytes:
                raise HTTPException(413, "Each document must be 10 MB or smaller.")
            content.extend(chunk)
        payload = bytes(content)
        valid_signature = (
            payload.startswith(b"%PDF-") if extension == ".pdf" else
            payload.startswith(b"\xff\xd8\xff") if extension in (".jpg", ".jpeg") else
            payload.startswith(b"\x89PNG\r\n\x1a\n")
        )
        if not payload or not valid_signature:
            raise HTTPException(415, "The file content does not match its PDF, JPG or PNG type.")

        storage_root = Path(settings.document_storage_path).resolve()
        storage_root.mkdir(parents=True, exist_ok=True)
        storage_key = uuid4().hex
        file_path = storage_root / storage_key
        try:
            with Session(engine) as db, db.begin():
                application = db.scalar(
                    select(LoanApplication).where(LoanApplication.id == application_id).with_for_update()
                )
                if application is None:
                    raise HTTPException(404, "Application not found.")
                field_upload = principal.account_kind == "staff"
                if field_upload and not can_submit_inspection(principal, application):
                    raise HTTPException(403, "An open inspection assigned to you is required.")
                if not field_upload and application.applicant_id != principal.account_id:
                    raise HTTPException(404, "Application not found.")
                if application.status in {"review_completed", "approved", "rejected", "cancelled"}:
                    raise HTTPException(409, "This application is complete or cancelled; documents can no longer be added.")
                if field_upload:
                    document_type = "inspection_" + uuid4().hex
                else:
                    requirements = category_requirements(load_policies(db, application.loan_category), application.loan_category,
                                                         application.employment_type, application.document_context)
                    if not any(item["id"] == document_type and item["classification"] != "not_applicable" for item in requirements):
                        raise HTTPException(400, "Choose a proof type from this application's document checklist.")
                count = db.scalar(
                    select(func.count()).select_from(ApplicationDocument)
                    .where(ApplicationDocument.application_id == application_id,
                           ApplicationDocument.uploaded_by_staff_id.is_not(None) if field_upload else ApplicationDocument.uploaded_by_staff_id.is_(None))
                ) or 0
                if count >= max_documents:
                    raise HTTPException(409, f"An application can have at most {max_documents} files.")
                import os

                descriptor = os.open(file_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(descriptor, "wb") as output:
                    output.write(payload)
                previous_version = db.scalar(
                    select(ApplicationDocument)
                    .where(
                        ApplicationDocument.application_id == application_id,
                        ApplicationDocument.document_type == document_type,
                    )
                    .order_by(ApplicationDocument.version_number.desc())
                    .limit(1)
                    .with_for_update()
                )
                document = ApplicationDocument(
                    id=str(uuid4()), application_id=application_id, storage_key=storage_key,
                    uploaded_by_staff_id=principal.account_id if field_upload else None,
                    original_filename=filename, content_type=content_type, document_type=document_type, size_bytes=len(payload),
                    version_number=(previous_version.version_number + 1) if previous_version else 1,
                    supersedes_document_id=previous_version.id if previous_version else None,
                )
                db.add(document)
                db.flush()
                db.refresh(document)
                result = ApplicationDocumentView.model_validate(document)
        except Exception:
            file_path.unlink(missing_ok=True)
            raise
        return result

    @router.get("/applications/{application_id}/documents/{document_id}/download")
    def download_application_document(
        application_id: str, document_id: str,
        principal: Annotated[Principal, authenticated], inline: bool = False,
    ):
        with Session(engine) as db:
            application = db.get(LoanApplication, application_id)
            document = db.get(ApplicationDocument, document_id)
            if application is None or document is None or document.application_id != application_id:
                raise HTTPException(404, "Document not found.")
            if principal.account_kind == "applicant" and application.applicant_id != principal.account_id:
                raise HTTPException(404, "Document not found.")
            if principal.account_kind == "staff" and not may_inspect(principal, application):
                raise HTTPException(404, "Document not found.")
            media_type = document.content_type
            filename = document.original_filename
            storage_key = document.storage_key
            drive_url = document.drive_url
        if drive_url:
            raise HTTPException(409, "This proof is a Google Drive link; open it from the document list.")
        storage_root = Path(settings.document_storage_path).resolve()
        file_path = (storage_root / storage_key).resolve()
        if file_path.parent != storage_root or not file_path.is_file():
            raise HTTPException(404, "Document not found.")
        return FileResponse(file_path, media_type=media_type if inline else "application/octet-stream", filename=filename,
                            content_disposition_type="inline" if inline else "attachment",
                            headers={"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
                                     "Content-Security-Policy": "sandbox; default-src 'none'"})

    @router.patch(
        "/applications/{application_id}/documents/{document_id}",
        response_model=ApplicationDocumentView,
    )
    def review_application_document(
        application_id: str, document_id: str, data: ApplicationDocumentReviewRequest,
        principal: Annotated[Principal, authenticated],
    ):
        if principal.account_kind != "staff":
            raise HTTPException(403, "Staff access required.")
        with Session(engine) as db, db.begin():
            application = db.scalar(
                select(LoanApplication).where(LoanApplication.id == application_id).with_for_update()
            )
            document = db.scalar(
                select(ApplicationDocument).where(
                    ApplicationDocument.id == document_id,
                    ApplicationDocument.application_id == application_id,
                ).with_for_update()
            )
            if application is None or document is None:
                raise HTTPException(404, "Document not found.")
            if application.status == "approved" or not may_review(principal, application):
                raise HTTPException(403, "This review belongs to a different authority or is closed.")
            if application.assigned_staff_id != principal.account_id:
                raise HTTPException(409, "Take this application for review before reviewing documents.")
            latest_version = db.scalar(
                select(func.max(ApplicationDocument.version_number)).where(
                    ApplicationDocument.application_id == application_id,
                    ApplicationDocument.document_type == document.document_type,
                )
            ) or document.version_number
            if document.version_number < latest_version:
                raise HTTPException(409, "This proof has been replaced. Review its latest version instead.")
            from_status = document.review_status
            document.review_status = data.status
            document.review_note = data.note.strip() if data.note else None
            document.reviewed_at = datetime.now(timezone.utc)
            document.reviewed_by_staff_id = principal.account_id
            db.add(ApplicationDocumentReviewEvent(
                id=str(uuid4()), document_id=document.id,
                reviewer_staff_id=principal.account_id,
                reviewer_name=principal.full_name, reviewer_role=principal.role_title,
                from_status=from_status, to_status=data.status,
                note=document.review_note,
            ))
            db.flush()
            db.refresh(document)
            result = ApplicationDocumentView.model_validate(document)
        return result

    @router.post("/credimate/chat")
    def credimate_chat(data: CrediMateRequest):
        api_key = settings.gemini_api_key.get_secret_value().strip()
        if not api_key:
            raise HTTPException(503, "Gemini is not configured.")
        contents = []
        for message in data.messages:
            role = message.get("role")
            content = message.get("content")
            if role not in {"user", "assistant"} or not isinstance(content, str) or len(content) > 4000:
                raise HTTPException(422, "Chat message is invalid.")
            contents.append({"role": "model" if role == "assistant" else "user", "parts": [{"text": content}]})
        payload = {
            "systemInstruction": {"parts": [{"text": (
                    "You are CrediMate, the helpful conversational assistant for the CrediVault loan "
                    "eligibility and application website. Answer naturally and clearly. Help with the "
                    "website, loan categories, application steps, documents, eligibility rules, inspection, "
                    "verification, and EMI. Never claim a loan is approved or rejected. Explain that the "
                    "expert system recommends and authorized human officers decide. Do not invent account "
                    "status or claim to see private files. Use 1 lakh = 100,000 INR. Below 2 lakh, physical "
                    "inspection is not mandatory. From 2 lakh to below 10 lakh, simple verification applies. "
                    "At 10 lakh and above, enhanced inspection applies. For unrelated questions, answer briefly when safe "
                    "and say when you do not know."
                )}]},
            "contents": contents,
            "generationConfig": {"temperature": 0.4, "maxOutputTokens": 500},
        }
        upstream = UrlRequest(
            f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent",
            data=json.dumps(payload).encode(),
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            method="POST",
        )
        for attempt in range(2):
            try:
                with urlopen(upstream, timeout=18) as response:
                    result = json.load(response)
                candidates = result.get("candidates") or []
                parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
                answer = "".join(part.get("text", "") for part in parts if not part.get("thought")).strip()
                if not answer:
                    raise HTTPException(502, "Gemini returned no text. Try rephrasing the question.")
                return {"answer": answer}
            except HTTPError as error:
                status = error.code
                upstream_reason = None
                try:
                    value = json.loads(error.read(16384)).get("error", {}).get("status")
                    if isinstance(value, str) and re.fullmatch(r"[A-Z][A-Z_]{0,39}", value):
                        upstream_reason = value
                except (OSError, ValueError, TypeError, AttributeError):
                    pass
                finally:
                    error.close()
                chat_logger.warning("CrediMate model %s upstream HTTP %s %s (attempt %s)",
                                    settings.gemini_model, status, upstream_reason or "", attempt + 1)
                if status in {500, 502, 503, 504} and attempt == 0:
                    sleep(0.6)
                    continue
                headers = {"X-Credimate-Upstream-Status": str(status)}
                if upstream_reason:
                    headers["X-Credimate-Upstream-Reason"] = upstream_reason
                if status == 429:
                    raise HTTPException(429, "The Gemini request limit was reached. Try again later.", headers=headers) from None
                if status in {500, 502, 503, 504}:
                    raise HTTPException(503, "Gemini is temporarily unavailable. Try again shortly.", headers=headers) from None
                raise HTTPException(502, "Gemini rejected the request.", headers=headers) from None
            except (URLError, TimeoutError, ValueError, KeyError, TypeError, AttributeError) as error:
                chat_logger.warning("CrediMate upstream failure: %s", type(error).__name__)
                raise HTTPException(502, "CrediMate could not reach Gemini. Try again later.") from None

    return router


def hash_staff_password(password: str) -> str:
    return hash_password(password)

