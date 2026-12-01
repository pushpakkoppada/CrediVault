import os
import unittest

from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, insert
from sqlalchemy.exc import IntegrityError

from app.config import Settings
from app.main import create_app
from app.models import Role


class OfflineTests(unittest.TestCase):
    def setUp(self):
        settings = Settings(postgres_host="127.0.0.1", postgres_port=1, postgres_password=SecretStr("test-only"))
        self.client = self.enterContext(TestClient(create_app(settings)))

    def test_database_url_supports_tls_and_special_passwords(self):
        settings = Settings(
            postgres_host="aws-0-ap-south-1.pooler.supabase.com",
            postgres_port=5432,
            postgres_db="postgres",
            postgres_user="postgres.projectref",
            postgres_password=SecretStr("local-test:p@ss"),
            postgres_sslmode="require",
        )
        url = settings.database_url()
        self.assertEqual(url.drivername, "postgresql+psycopg")
        self.assertEqual(url.password, "local-test:p@ss")
        self.assertEqual(url.query["sslmode"], "require")
        self.assertEqual(settings.database_connect_args(), {"connect_timeout": 5})
        transaction_pooler = settings.model_copy(update={"postgres_port": 6543})
        self.assertEqual(transaction_pooler.database_connect_args(), {"connect_timeout": 5, "prepare_threshold": None})

    def test_liveness_is_independent_of_database(self):
        response = self.client.get("/api/v1/health/live")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"service": "credivault", "status": "ok"})

    def test_unreachable_database_reports_unavailable(self):
        for path in ("/api/v1/health/ready", "/api/v1/roles"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.json(), {"detail": "Database or schema unavailable."})

    def test_role_catalog_is_read_only(self):
        self.assertEqual(self.client.post("/api/v1/roles", json={"code": "new"}).status_code, 405)

    def test_openapi_documents_public_endpoints(self):
        self.assertEqual(set(self.client.get("/openapi.json").json()["paths"]), {
            "/api/v1/roles", "/api/v1/registrations", "/api/v1/health/live", "/api/v1/health/ready",
            "/api/v1/auth/login", "/api/v1/auth/logout", "/api/v1/auth/me",
            "/api/v1/workspaces/applicant", "/api/v1/workspaces/staff",
            "/api/v1/applications",
            "/api/v1/applications/mine",
            "/api/v1/applications/queue",
            "/api/v1/applications/{application_id}/assign-to-me",
            "/api/v1/applications/{application_id}/status",
            "/api/v1/applications/{application_id}/cancel",
            "/api/v1/applications/{application_id}/events",
            "/api/v1/applications/{application_id}/assessment",
            "/api/v1/applications/{application_id}/assessment/what-if",
            "/api/v1/applications/{application_id}/assessment-history",
            "/api/v1/applications/{application_id}/documents",
            "/api/v1/applications/{application_id}/documents/{document_id}",
            "/api/v1/applications/{application_id}/documents/{document_id}/download",
            "/api/v1/applications/{application_id}/document-review-history",
            "/api/v1/applications/{application_id}/document-requirements",
            "/api/v1/document-requirements/preview",
            "/api/v1/document-requirement-policies/{loan_category}",
            "/api/v1/document-requirement-policies/{loan_category}/{document_type}",
            "/api/v1/review-policies",
            "/api/v1/review-policies/{loan_category}",
            "/api/v1/staff-directory",
            "/api/v1/applicant-directory",
            "/api/v1/demo-applications",
            "/api/v1/expert-demo",
            "/api/v1/credimate/chat",
            "/api/v1/workspace-summary",
            "/api/v1/application-locations",
            "/api/v1/applicant-feedback",
            "/api/v1/staff-members",
            "/api/v1/support", "/api/v1/support/{ticket_id}/close", "/api/v1/support/{ticket_id}/code",
            "/api/v1/auth/reset-password", "/api/v1/applications/{application_id}/inspection",
            "/api/v1/applications/{application_id}/inspection/complete",
            "/api/v1/applications/{application_id}/submit",
        })


@unittest.skipUnless(os.getenv("CV_TEST_POSTGRES") == "1", "Set CV_TEST_POSTGRES=1 against a migrated development database.")
class PostgreSQLTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings()
        self.client = self.enterContext(TestClient(create_app(self.settings)))

    def test_migrated_database_is_ready(self):
        response = self.client.get("/api/v1/health/ready")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ready")

    def test_exact_role_hierarchy(self):
        response = self.client.get("/api/v1/roles")
        self.assertEqual(response.status_code, 200)
        rows = [(r["code"], r["admin_level"], r["reports_to"]) for r in response.json()]
        self.assertEqual(rows, [
            ("applicant", None, None), ("admin_department", 0, "district_admin"), ("field_officer", 1, "district_admin"),
            ("district_admin", 2, "state_admin"), ("state_admin", 3, "main_admin"),
            ("main_admin", 4, None),
        ])

    def test_database_rejects_an_extra_administrative_level(self):
        engine = create_engine(self.settings.database_url(), connect_args=self.settings.database_connect_args())
        self.addCleanup(engine.dispose)
        with self.assertRaises(IntegrityError), engine.begin() as connection:
            connection.execute(insert(Role).values(code="test_invalid", title="Invalid level",
                admin_level=5, reports_to="main_admin"))
