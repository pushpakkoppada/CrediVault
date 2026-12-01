from datetime import datetime, timezone
import unittest

from app.auth import Principal, PublicLoanApplication, may_review
from app.models import LoanApplication


class ReviewAuthorityTests(unittest.TestCase):
    def test_tier_boundaries_and_authorized_reviewers(self):
        now = datetime.now(timezone.utc)
        for amount, role, inspection in (
            (199_999, "admin_department", "none_required"),
            (200_000, "admin_department", "simple"),
            (200_001, "district_admin", "simple"),
            (999_999, "district_admin", "simple"),
            (1_000_000, "district_admin", "enhanced"),
            (1_000_001, "state_admin", "enhanced"),
            (5_000_000, "state_admin", "enhanced"),
            (5_000_001, "main_admin", "enhanced"),
        ):
            with self.subTest(amount=amount):
                application = LoanApplication(
                    id="test", loan_category="personal", requested_amount=amount,
                    tenure_months=12, purpose="Test application", monthly_income=100_000,
                    employment_type="salaried", document_context={}, status="submitted",
                    created_at=now, updated_at=now,
                )
                public = PublicLoanApplication.model_validate(application).model_dump()
                self.assertEqual(public["review_role"], role)
                self.assertEqual(public["physical_verification"], inspection)
                levels = ["field_officer", "admin_department", "district_admin", "state_admin", "main_admin"]
                for staff_role in levels:
                    staff = Principal("staff", 1, "Test officer", "test@example.com", staff_role, staff_role)
                    self.assertEqual(may_review(staff, application), levels.index(staff_role) >= levels.index(role))
                application.status = "cancelled"
                self.assertFalse(may_review(Principal("staff", 1, "Test", "test@example.com", role, role), application))
