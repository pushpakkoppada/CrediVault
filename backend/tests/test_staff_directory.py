import unittest
from collections import Counter
from hashlib import sha256
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.staff_directory import DemoSessions, demo_applicants, directory_page, load_directory


class StaffDirectoryTests(unittest.TestCase):
    def test_demo_main_admin_can_browse_both_demo_directories_only(self):
        _, directory = load_directory()
        main = next(row for row in directory.values() if row.role_code == "main_admin")
        password = "synthetic-main-directory-password"
        credentials = {main.email: sha256(password.encode()).hexdigest()}
        settings = Settings(postgres_host="127.0.0.1", postgres_port=1)
        with patch.object(DemoSessions, "password_hashes", return_value=credentials):
            with TestClient(create_app(settings), client=("127.0.0.1", 50002)) as client:
                login = client.post("/api/v1/auth/login", json={"email": main.email, "password": password, "workspace": "staff"})
                self.assertEqual(login.status_code, 200)
                applicants = client.get("/api/v1/applicant-directory", params={"offset": 9999}).json()
                self.assertEqual(applicants["total"], 10_000)
                self.assertEqual(len(applicants["applicants"]), 1)
                self.assertIn("subdistrict_name", applicants["applicants"][0])
                self.assertNotIn("password", applicants["applicants"][0])
                self.assertEqual(client.get("/api/v1/staff-directory").json()["total"], 7931)
                for resource in ("staff-directory", "applicant-directory"):
                    self.assertEqual(client.get(f"/api/v1/{resource}", params={"source": "live"}).status_code, 403)

    def test_demo_applicant_sign_in_has_no_access_to_live_applications(self):
        accounts = demo_applicants()
        self.assertEqual(len(accounts), 10_000)
        account = next(iter(accounts.values()))
        password = "synthetic-applicant-password"
        payload = {"email": account.email, "password": password, "workspace": "applicant"}
        settings = Settings(postgres_host="127.0.0.1", postgres_port=1)
        with patch.object(DemoSessions, "password_hashes", return_value={account.email: sha256(password.encode()).hexdigest()}):
            with TestClient(create_app(settings), client=("127.0.0.1", 50001)) as client:
                self.assertEqual(client.post("/api/v1/auth/login", json={**payload, "workspace": "staff"}).status_code, 401)
                login = client.post("/api/v1/auth/login", json=payload)
                self.assertEqual(login.status_code, 200)
                self.assertTrue(login.json()["demo_applicant"])
                self.assertFalse(login.json()["directory_only"])
                self.assertEqual(client.get("/api/v1/auth/me").json()["email"], account.email)
                self.assertEqual(client.get("/api/v1/applications/mine").status_code, 403)
                self.assertEqual(client.get("/api/v1/staff-directory").status_code, 403)
                self.assertEqual(client.post("/api/v1/auth/logout").status_code, 204)
                self.assertEqual(client.get("/api/v1/auth/me").status_code, 401)

    def test_snapshot_coverage_and_reporting_lines(self):
        _, directory = load_directory()
        self.assertEqual(Counter(officer.role_code for officer in directory.values()), {
            "field_officer": 7112, "district_admin": 790, "state_admin": 28, "main_admin": 1,
        })
        for officer in directory.values():
            if officer.reports_to is not None:
                supervisor = directory[officer.reports_to]
                if officer.role_code == "field_officer":
                    self.assertEqual(supervisor.district_code, officer.district_code)
        field = next(row for row in directory.values() if row.role_code == "field_officer")
        self.assertEqual(directory_page(field, None, None, None, "", 0, 25)["total"], 1)
        district = directory[field.reports_to]
        self.assertTrue(all(row["district_code"] == district.district_code for row in
                            directory_page(district, None, None, None, "", 0, 25)["officers"]))

    def test_demo_sign_in_is_local_and_cannot_open_applicant_records(self):
        _, directory = load_directory()
        officer = next(row for row in directory.values() if row.role_code == "field_officer")
        secret = "synthetic-test-password-unused"
        credentials = {officer.email: sha256(secret.encode()).hexdigest()}
        payload = {"email": officer.email, "password": secret, "workspace": "staff"}
        settings = Settings(postgres_host="127.0.0.1", postgres_port=1)
        with patch.object(DemoSessions, "password_hashes", return_value=credentials):
            with TestClient(create_app(settings), client=("127.0.0.1", 50000)) as client:
                self.assertEqual(client.get("/api/v1/staff-directory").status_code, 401)
                login = client.post("/api/v1/auth/login", json=payload)
                self.assertEqual(login.status_code, 200)
                self.assertTrue(login.json()["directory_only"])
                self.assertEqual(client.get("/api/v1/auth/me").status_code, 200)
                listing = client.get("/api/v1/staff-directory").json()
                self.assertEqual(listing["total"], 1)
                self.assertNotIn("password", listing["officers"][0])
                self.assertEqual(client.get("/api/v1/applications/queue").status_code, 403)
                self.assertEqual(client.get("/api/v1/review-policies").status_code, 403)
                self.assertEqual(client.post("/api/v1/auth/logout").status_code, 204)
                self.assertEqual(client.get("/api/v1/staff-directory").status_code, 401)
            with TestClient(create_app(settings), client=("192.0.2.1", 50000)) as remote:
                self.assertEqual(remote.post("/api/v1/auth/login", json=payload).status_code, 401)
