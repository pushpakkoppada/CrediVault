"""Create a staff account from an interactive shell after database migration."""
from getpass import getpass
import sys

from pydantic import BaseModel, EmailStr, ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from .auth import hash_staff_password
from .config import Settings
from .models import ApplicantAccount, Role, StaffAccount
from .staff_directory import DEMO_EMAIL_SUFFIXES

STAFF_ROLES = [
    ("field_officer", "Field Officer"),
    ("district_admin", "District Administration"),
    ("state_admin", "State Administration"),
    ("main_admin", "Main Administrator"),
    ("admin_department", "Administrative Department"),
]


class EmailInput(BaseModel):
    email: EmailStr


def main() -> int:
    full_name = input("Staff full name: ").strip()
    if not full_name or len(full_name) > 100:
        print("Enter a name between 1 and 100 characters.", file=sys.stderr)
        return 2
    try:
        email = str(EmailInput(email=input("Work email: ").strip()).email).lower()
    except ValidationError:
        print("Enter a valid email address.", file=sys.stderr)
        return 2
    if email.endswith(DEMO_EMAIL_SUFFIXES):
        print("Use a work email for regular staff accounts.", file=sys.stderr)
        return 2
    print("Select the staff role:")
    for index, (_code, title) in enumerate(STAFF_ROLES, start=1):
        print(f"  {index}. {title}")
    selection = input("Role number: ").strip()
    if not selection.isdigit() or not 1 <= int(selection) <= len(STAFF_ROLES):
        print("Choose one of the listed staff roles.", file=sys.stderr)
        return 2
    role_code, role_title = STAFF_ROLES[int(selection) - 1]
    password = getpass("Password (12–128 characters): ")
    confirmation = getpass("Confirm password: ")
    if not 12 <= len(password) <= 128 or password != confirmation:
        print("Passwords must match and contain 12 to 128 characters.", file=sys.stderr)
        return 2

    settings = Settings()
    engine = create_engine(settings.database_url(), pool_pre_ping=True, connect_args=settings.database_connect_args())
    try:
        with Session(engine) as db, db.begin():
            if db.scalar(select(ApplicantAccount.id).where(ApplicantAccount.email == email)) is not None \
                    or db.scalar(select(StaffAccount.id).where(StaffAccount.email == email)) is not None:
                print("An account already uses this email address.", file=sys.stderr)
                return 2
            if db.get(Role, role_code) is None:
                print("The role catalog is unavailable. Apply database migrations first.", file=sys.stderr)
                return 2
            db.add(StaffAccount(full_name=full_name, email=email,
                                password_hash=hash_staff_password(password), role_code=role_code))
    except Exception:
        print("Could not create the staff account. Check that migrations are applied and the database is ready.",
              file=sys.stderr)
        return 1
    finally:
        engine.dispose()
    print(f"Created active staff account for {email} with role {role_title}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
