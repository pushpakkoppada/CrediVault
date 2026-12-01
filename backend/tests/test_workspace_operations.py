from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.staff_directory import demo_applicants, load_directory


class WorkspaceOperationsTests(unittest.TestCase):
    def test_applicant_feedback_members_and_application_counts(self):
        storage = Path(self.enterContext(TemporaryDirectory())) / "workspace.sqlite3"
        app = create_app(Settings(workspace_records_path=storage))
        applicant = next(iter(demo_applicants().values()))
        snapshot, officers = load_directory()
        admin = next(officer for officer in officers.values() if officer.role_code == "main_admin")
        password = "test-only-password"
        self.enterContext(patch("app.staff_directory.DemoSessions.password_hashes", return_value={
            identity.email: sha256(password.encode()).hexdigest() for identity in (applicant, admin)
        }))
        applicant_client = self.enterContext(TestClient(app, client=("127.0.0.1", 51001)))
        admin_client = self.enterContext(TestClient(app, client=("127.0.0.1", 51002)))
        for client, identity, workspace in ((applicant_client, applicant, "applicant"), (admin_client, admin, "staff")):
            login = client.post("/api/v1/auth/login", json={
                "email": identity.email, "password": password, "workspace": workspace,
            })
            self.assertEqual(login.status_code, 200, login.text)

        feedback = "/api/v1/applicant-feedback"
        self.assertEqual(applicant_client.get(feedback).status_code, 403)
        self.assertEqual(admin_client.post(feedback, json={"rating": 4, "message": "Test"}).status_code, 403)
        self.assertEqual(applicant_client.post(feedback, json={"rating": 4, "message": "Clear application status."}).status_code, 201)
        inbox = admin_client.get(feedback).json()
        self.assertEqual(inbox["total"], 1)
        self.assertEqual(inbox["feedback"][0]["email"], applicant.email)
        self.assertEqual(inbox["feedback"][0]["message"], "Clear application status.")

        path = "/api/v1/staff-members"
        subdistrict, district, state, name = snapshot["subdistricts"][0]
        member = {"name": "Test Member", "email": "member@example.com", "mobile": "9000000000",
                  "role": "field_officer", "state": state, "district": district, "subdistrict": subdistrict}
        self.assertEqual(applicant_client.post(path, json=member).status_code, 403)
        self.assertEqual(admin_client.post(path, json={**member, "district": -1}).status_code, 422)
        self.assertEqual(admin_client.post(path, json=member).status_code, 201)
        self.assertEqual(admin_client.post(path, json=member).status_code, 409)
        self.assertEqual(admin_client.get(path).json()["members"][0]["subdistrict"], name)

        stats = admin_client.get("/api/v1/workspace-summary").json()
        self.assertEqual(stats["received"], 5_000)
        self.assertEqual(sum(stats[stage] for stage in ("pending", "on_courier", "on_inspection", "done")), 5_000)
        self.assertTrue(stats["on_courier"] > 0 and stats["on_inspection"] > 0)
