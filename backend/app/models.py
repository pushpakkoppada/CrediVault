from datetime import datetime

from sqlalchemy import DateTime, Index, func, CheckConstraint, JSON
from sqlalchemy import CheckConstraint, ForeignKey, SmallInteger, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Role(Base):
    __tablename__ = "roles"
    __table_args__ = (
        CheckConstraint(
            "(code = 'applicant' AND admin_level IS NULL AND reports_to IS NULL) OR "
            "(code = 'admin_department' AND admin_level = 0 AND reports_to = 'district_admin') OR "
            "(code <> 'applicant' AND admin_level IS NOT NULL AND admin_level BETWEEN 1 AND 4 AND "
            "((admin_level = 4 AND reports_to IS NULL) OR (admin_level < 4 AND reports_to IS NOT NULL)))",
            name="ck_roles_hierarchy",
        ),
        CheckConstraint("reports_to IS NULL OR reports_to <> code", name="ck_roles_parent"),
    )

    code: Mapped[str] = mapped_column(String(32), primary_key=True)
    title: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    admin_level: Mapped[int | None] = mapped_column(SmallInteger, unique=True)
    reports_to: Mapped[str | None] = mapped_column(ForeignKey("roles.code", ondelete="RESTRICT"))


class ApplicantAccount(Base):
    __tablename__ = "applicant_accounts"
    __table_args__ = (CheckConstraint("role_code = 'applicant'", name="ck_signup_applicant"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    mobile: Mapped[str] = mapped_column(String(10), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    consent_version: Mapped[str] = mapped_column(String(32))
    consent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code", ondelete="RESTRICT"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class StaffAccount(Base):
    __tablename__ = "staff_accounts"
    __table_args__ = (CheckConstraint("role_code <> 'applicant'", name="ck_staff_non_applicant_role"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(254), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code", ondelete="RESTRICT"), nullable=False)
    active: Mapped[bool] = mapped_column(default=True, nullable=False, server_default="true")
    territory: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class AuthSession(Base):
    __tablename__ = "auth_sessions"
    __table_args__ = (CheckConstraint("account_kind IN ('applicant', 'staff')", name="ck_auth_session_kind"),)

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    account_kind: Mapped[str] = mapped_column(String(12), nullable=False)
    account_id: Mapped[int] = mapped_column(nullable=False)
    role_code: Mapped[str] = mapped_column(ForeignKey("roles.code", ondelete="RESTRICT"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)


class LoanApplication(Base):
    __tablename__ = "loan_applications"
    __table_args__ = (
        CheckConstraint("loan_category IN ('personal', 'home', 'education', 'vehicle', 'business', 'agriculture', 'medical')", name="ck_loan_applications_category"),
        CheckConstraint("status IN ('draft', 'submitted', 'in_review', 'information_requested', 'review_completed', 'cancelled', 'approved', 'rejected')", name="ck_loan_applications_status"),
        CheckConstraint("requested_amount BETWEEN 1000 AND 100000000", name="ck_loan_applications_amount"),
        CheckConstraint("tenure_months BETWEEN 1 AND 360", name="ck_loan_applications_tenure"),
        CheckConstraint("monthly_income BETWEEN 0 AND 100000000", name="ck_loan_applications_income"),
        CheckConstraint("employment_type IN ('salaried', 'self_employed', 'agriculture', 'other')", name="ck_loan_applications_employment"),
        Index("ix_loan_applications_status_created", "status", "created_at"),
        Index("ix_loan_applications_applicant_created", "applicant_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    applicant_id: Mapped[int] = mapped_column(ForeignKey("applicant_accounts.id", ondelete="CASCADE"), nullable=False)
    loan_category: Mapped[str] = mapped_column(String(32), nullable=False)
    requested_amount: Mapped[int] = mapped_column(nullable=False)
    tenure_months: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    purpose: Mapped[str] = mapped_column(String(500), nullable=False)
    monthly_income: Mapped[int] = mapped_column(nullable=False)
    employment_type: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, server_default="submitted")
    rejection_reason: Mapped[str | None] = mapped_column(String(500))
    consent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    document_context: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    assigned_staff_id: Mapped[int | None] = mapped_column(ForeignKey("staff_accounts.id", ondelete="SET NULL"))
    inspection_findings: Mapped[str | None] = mapped_column(String(2000))
    inspection_officer_id: Mapped[int | None] = mapped_column(ForeignKey("staff_accounts.id", ondelete="RESTRICT"))
    inspection_assigned_by: Mapped[int | None] = mapped_column(ForeignKey("staff_accounts.id", ondelete="RESTRICT"))
    inspection_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    assigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ApplicationDocument(Base):
    __tablename__ = "application_documents"
    __table_args__ = (
        CheckConstraint("review_status IN ('pending', 'accepted', 'rejected')", name="ck_application_document_status"),
        CheckConstraint("size_bytes BETWEEN 1 AND 10485760", name="ck_application_document_size"),
        CheckConstraint("version_number >= 1", name="ck_application_document_version"),
        Index("ix_application_documents_application_created", "application_id", "created_at"),
        Index("uq_application_document_version", "application_id", "document_type", "version_number", unique=True),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    application_id: Mapped[str] = mapped_column(ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    drive_url: Mapped[str | None] = mapped_column(String(512))
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False)
    document_type: Mapped[str | None] = mapped_column(String(64))
    version_number: Mapped[int] = mapped_column(nullable=False, default=1, server_default="1")
    supersedes_document_id: Mapped[str | None] = mapped_column(ForeignKey("application_documents.id", ondelete="SET NULL"))
    size_bytes: Mapped[int] = mapped_column(nullable=False)
    review_status: Mapped[str] = mapped_column(String(16), nullable=False, server_default="pending")
    review_note: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    uploaded_by_staff_id: Mapped[int | None] = mapped_column(ForeignKey("staff_accounts.id", ondelete="RESTRICT"))
    reviewed_by_staff_id: Mapped[int | None] = mapped_column(ForeignKey("staff_accounts.id", ondelete="SET NULL"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class ApplicationDocumentReviewEvent(Base):
    __tablename__ = "application_document_review_events"
    __table_args__ = (
        CheckConstraint("from_status IN ('pending', 'accepted', 'rejected')", name="ck_document_review_event_from_status"),
        CheckConstraint("to_status IN ('accepted', 'rejected')", name="ck_document_review_event_to_status"),
        Index("ix_document_review_events_document_created", "document_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("application_documents.id", ondelete="CASCADE"), nullable=False)
    reviewer_staff_id: Mapped[int | None] = mapped_column(ForeignKey("staff_accounts.id", ondelete="SET NULL"))
    reviewer_name: Mapped[str] = mapped_column(String(100), nullable=False)
    reviewer_role: Mapped[str] = mapped_column(String(64), nullable=False)
    from_status: Mapped[str] = mapped_column(String(16), nullable=False)
    to_status: Mapped[str] = mapped_column(String(16), nullable=False)
    note: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class ReviewPolicy(Base):
    __tablename__ = "review_policies"
    __table_args__ = (
        CheckConstraint("loan_category IN ('personal', 'home', 'education', 'vehicle', 'business', 'agriculture', 'medical')", name="ck_review_policy_category"),
        CheckConstraint("minimum_monthly_income BETWEEN 0 AND 100000000", name="ck_review_policy_income"),
    )

    loan_category: Mapped[str] = mapped_column(String(32), primary_key=True)
    minimum_monthly_income: Mapped[int] = mapped_column(nullable=False)
    version: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="1")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    updated_by_staff_id: Mapped[int] = mapped_column(ForeignKey("staff_accounts.id", ondelete="RESTRICT"), nullable=False)


class DocumentRequirementPolicy(Base):
    __tablename__ = "document_requirement_policies"
    __table_args__ = (
        CheckConstraint("loan_category IN ('personal', 'home', 'education', 'vehicle', 'business', 'agriculture', 'medical')", name="ck_document_requirement_policy_category"),
        CheckConstraint("classification IN ('mandatory', 'conditional', 'optional', 'not_applicable')", name="ck_document_requirement_policy_classification"),
    )

    loan_category: Mapped[str] = mapped_column(String(32), primary_key=True)
    custom_label: Mapped[str | None] = mapped_column(String(100))
    document_type: Mapped[str] = mapped_column(String(64), primary_key=True)
    classification: Mapped[str] = mapped_column(String(16), nullable=False)
    version: Mapped[int] = mapped_column(SmallInteger, nullable=False, server_default="1")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    updated_by_staff_id: Mapped[int] = mapped_column(ForeignKey("staff_accounts.id", ondelete="RESTRICT"), nullable=False)


class EligibilityAssessment(Base):
    __tablename__ = "eligibility_assessments"
    __table_args__ = (Index("ix_assessment_application_created", "application_id", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    application_id: Mapped[str] = mapped_column(ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False)
    rule_set_version: Mapped[str] = mapped_column(String(100), nullable=False)
    result: Mapped[str] = mapped_column(String(100), nullable=False)
    checks: Mapped[dict] = mapped_column(JSON, nullable=False)
    assessed_by_staff_id: Mapped[int] = mapped_column(ForeignKey("staff_accounts.id", ondelete="RESTRICT"), nullable=False)
    assessed_by_name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class LoanApplicationEvent(Base):
    __tablename__ = "loan_application_events"
    __table_args__ = (
        CheckConstraint("event_type IN ('submitted', 'assigned', 'status_changed')", name="ck_loan_application_events_type"),
        CheckConstraint("actor_kind IN ('applicant', 'staff')", name="ck_loan_application_events_actor_kind"),
        Index("ix_loan_application_events_application_created", "application_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[str] = mapped_column(ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False)
    event_type: Mapped[str] = mapped_column(String(24), nullable=False)
    actor_kind: Mapped[str] = mapped_column(String(12), nullable=False)
    actor_id: Mapped[int] = mapped_column(nullable=False)
    actor_name: Mapped[str] = mapped_column(String(100), nullable=False)
    actor_role: Mapped[str] = mapped_column(String(64), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(32))
    to_status: Mapped[str | None] = mapped_column(String(32))
    note: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class SupportRequest(Base):
    __tablename__ = "support_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(16))
    workspace: Mapped[str] = mapped_column(String(12))
    email: Mapped[str] = mapped_column(String(254))
    message: Mapped[str] = mapped_column(String(2000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    closed: Mapped[bool] = mapped_column(default=False, server_default="false")
    reset_digest: Mapped[str | None] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reset_account_id: Mapped[int | None]
