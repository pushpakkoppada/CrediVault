import os
import secrets
import unittest
from hashlib import scrypt
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.main import create_app
from app.models import ApplicantAccount


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings()
        self.client = self.enterContext(TestClient(create_app(self.settings)))
        self.data = dict(full_name="Sample Applicant", email=f"{uuid4().hex}@example.com",
                         mobile=f"9{secrets.randbelow(10**9):09d}", password="test-only-password",
                         confirmation="test-only-password", consent=True)

    def test_rejects_invalid_data_without_echoing_credentials(self):
        for field, value in (("role_code", "main_admin"), ("confirmation", "mismatch"),
                             ("consent", False), ("mobile", "abc"), ("email", "invalid")):
            with self.subTest(field=field):
                result = self.client.post("/api/v1/registrations", json={**self.data, field: value})
                self.assertEqual(result.status_code, 422)
                self.assertNotIn(self.data["password"], result.text)

    @unittest.skipUnless(os.getenv("CV_TEST_POSTGRES") == "1", "Requires a migrated test database")
    def test_registration_activates_only_one_applicant_without_otp(self):
        engine = create_engine(self.settings.database_url(), connect_args=self.settings.database_connect_args())
        self.addCleanup(engine.dispose)
        def cleanup():
            with engine.begin() as conn:
                conn.execute(delete(ApplicantAccount).where(ApplicantAccount.email == self.data["email"]))
        self.addCleanup(cleanup)
        url = "/api/v1/registrations"
        result = self.client.post(url, json=self.data)
        self.assertEqual(result.status_code, 201, result.text)
        self.assertEqual(result.json(), {"status": "created"})
        for changes in ({"email": self.data["email"].upper()}, {"email": "another@example.com"}):
            self.assertEqual(self.client.post(url, json={**self.data, **changes}).status_code, 409)
        with Session(engine) as session:
            account = session.scalars(select(ApplicantAccount).where(ApplicantAccount.email == self.data["email"])).one()
            self.assertEqual(account.role_code, "applicant")
            self.assertIsNone(account.verified_at)
            self.assertIsNotNone(account.consent_at)
            _, n, r, p, salt, digest = account.password_hash.split("$")
            recomputed = scrypt(self.data["password"].encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r),
                                p=int(p), maxmem=64*1024*1024)
            self.assertEqual(recomputed.hex(), digest)
