"""Exercise the portal routes against isolated users, storage and cases."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.auth import SESSION_COOKIE, auth_router
from app.config import Settings
from app.models import ApplicantAccount, AuthSession, Base, LoanApplication, Role, StaffAccount


class PortalWorkflows(TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        engine = create_engine("sqlite:///" + (root / "test.db").as_posix())
        self.engine = engine
        self.addCleanup(engine.dispose)
        Base.metadata.create_all(engine)
        roles = [("applicant", None, None), ("admin_department", 0, "district_admin"),
                 ("field_officer", 1, "district_admin"), ("district_admin", 2, "state_admin"),
                 ("state_admin", 3, "main_admin"), ("main_admin", 4, None)]
        self.location = {"state_code": 1, "district_code": 2, "subdistrict_code": 3}
        with Session(engine) as db, db.begin():
            for role, level, parent in roles:
                db.add(Role(code=role, title=role, admin_level=level, reports_to=parent))
            db.add(ApplicantAccount(id=1, email="applicant@example.org", full_name="Test Applicant",
                   mobile="9876543210", role_code="applicant", password_hash="unused", consent_version="test"))
            for i, role in enumerate(("main_admin", "district_admin", "field_officer", "field_officer", "admin_department"), 1):
                territory = dict(self.location) if role == "field_officer" else {"state_code": 1, "district_code": 2}
                if i == 4:
                    territory["district_code"] = 9
                db.add(StaffAccount(id=i, role_code=role, email=f"staff{i}@example.org",
                                    full_name=f"Staff {i}", password_hash="unused", territory=territory))
            for token, kind, account, role in [
                ("owner","applicant",1,"applicant"), ("admin","staff",1,"main_admin"),
                ("district","staff",2,"district_admin"), ("field","staff",3,"field_officer"),
                ("outside","staff",4,"field_officer"), ("department","staff",5,"admin_department")]:
                db.add(AuthSession(token_hash=sha256(token.encode()).hexdigest(), account_kind=kind,
                                   account_id=account, role_code=role, expires_at=datetime.now(timezone.utc)+timedelta(hours=1)))
            db.add(LoanApplication(id="sample", applicant_id=1, loan_category="personal", requested_amount=200000,
                                   monthly_income=20000, tenure_months=12, employment_type="other", purpose="Test case",
                                   document_context={"purpose_type":"general","territory":self.location}))
        app = FastAPI()
        app.include_router(auth_router(engine, Settings(document_storage_path=root / "uploads")))
        self.client = self.enterContext(TestClient(app))

    def use(self, token):
        self.client.cookies.clear()
        self.client.cookies.set(SESSION_COOKIE, token)

    def upload_proof(self, case, document_type, filename="proof.pdf"):
        return self.client.post(case + "/documents", content=b"%PDF-1.4 synthetic test",
                                headers={"Content-Type": "application/pdf", "X-Document-Name": filename,
                                         "X-Document-Type": document_type})

    def test_custom_proof_and_inspection(self):
        case = "/api/v1/applications/sample"
        policies = "/api/v1/document-requirement-policies/personal"
        headers = {"Content-Type":"application/pdf", "X-Document-Name":"sample.pdf"}
        content = b"%PDF-1.4 synthetic test"
        proof = {"label":"CIBIL score image", "classification":"mandatory"}
        self.use("admin")
        created = self.client.post(policies, json=proof)
        self.assertEqual(created.status_code, 201, created.text)
        doc_type = created.json()["id"]
        self.assertEqual(self.client.post(policies, json=proof).status_code, 409)
        self.use("owner")
        self.assertEqual(self.client.delete(policies + "/" + doc_type).status_code, 403)
        checklist = self.client.get(case + "/document-requirements").json()["requirements"]
        self.assertTrue(any(x["label"] == proof["label"] and x["id"] == doc_type for x in checklist))
        self.assertEqual(self.client.post(case + "/documents/drive-link", json={
            "document_type": doc_type, "drive_url": "https://drive.google.com/file/d/0123456789abcdef/view"}).status_code, 405)
        doc = self.upload_proof(case, doc_type, "cibil-score.pdf")
        self.assertEqual(doc.status_code, 201, doc.text)
        download = case + "/documents/" + doc.json()["id"] + "/download"
        self.use("district")
        self.assertEqual(self.client.get(download + "?inline=true").content, content)
        self.assertEqual(self.client.put(case + "/inspection", json={"officer_id":4}).status_code, 422)
        self.assertEqual(self.client.put(case + "/inspection", json={"officer_id":3}).status_code, 204)
        self.use("outside")
        self.assertEqual(self.client.get(download).status_code, 404)
        self.assertEqual(self.client.post(case + "/documents", content=content, headers=headers).status_code, 403)
        self.use("department")
        self.assertEqual(self.client.post(case + "/assign-to-me").status_code, 200)
        status = case + "/status"
        self.assertEqual(self.client.patch(status, json={"status":"in_review"}).status_code, 200)
        self.assertEqual(self.client.patch(status, json={"status":"review_completed"}).status_code, 409)
        self.use("owner")
        for requirement in checklist:
            if requirement["classification"] == "mandatory" and requirement["id"] != doc_type:
                upload = self.upload_proof(case, requirement["id"])
                self.assertEqual(upload.status_code, 201, upload.text)
        self.use("field")
        self.assertEqual(self.client.get("/api/v1/applications/queue?stage=on_inspection").json()[0]["id"], "sample")
        self.assertEqual(self.client.post(case + "/assign-to-me").status_code, 403)
        report = {"findings":"Synthetic verification completed."}
        self.assertEqual(self.client.post(case + "/inspection/complete", json=report).status_code, 409)
        proof_file = self.client.post(case + "/documents", content=content, headers=headers)
        self.assertEqual(proof_file.status_code, 201, proof_file.text)
        self.assertEqual(proof_file.json()["uploaded_by_staff_id"], 3)
        self.assertEqual(self.client.post(case + "/inspection/complete", json=report).status_code, 204)
        self.use("department")
        for state in ["review_completed", "approved"]:
            self.assertEqual(self.client.patch(status, json={"status":state}).status_code, 200)
        self.use("admin")
        self.assertEqual(self.client.delete(policies + "/" + doc_type).status_code, 204)
        self.assertEqual(self.client.get(download).content, content)
        self.use("owner")
        self.assertNotIn(doc_type, [r["id"] for r in self.client.get(case + "/document-requirements").json()["requirements"]])

    def test_support_and_single_use_reset(self):
        support = "/api/v1/support"
        payload = {"email":"applicant@example.org","workspace":"applicant"}
        self.assertEqual(self.client.post(support, json={**payload,"kind":"contact","message":"Please contact me."}).status_code, 202)
        self.assertEqual(self.client.post(support, json={**payload,"kind":"reset"}).status_code, 202)
        self.use("owner")
        self.assertEqual(self.client.get(support).status_code, 403)
        self.use("admin")
        contact, reset = self.client.get(support).json()
        self.assertEqual(self.client.post(f"{support}/{contact['id']}/close").status_code, 204)
        issue = f"{support}/{reset['id']}/code"
        code = self.client.post(issue).json()["code"]
        self.use("owner")
        password = "test-only-password"
        body = {"password":password,"code":code}
        self.assertEqual(self.client.post("/api/v1/auth/reset-password", json=body).status_code, 204)
        self.assertEqual(self.client.post("/api/v1/auth/reset-password", json=body).status_code, 400)
        self.assertEqual(self.client.get("/api/v1/auth/me").status_code, 401)
        self.assertEqual(self.client.post("/api/v1/auth/login", json={**payload,"password":password}).status_code, 200)

    def test_applicant_must_upload_mandatory_proofs_before_submission(self):
        with Session(self.engine) as db, db.begin():
            db.get(LoanApplication, "sample").status = "draft"
        self.use("owner")
        case = "/api/v1/applications/sample"
        self.assertEqual(self.client.post(case + "/submit").status_code, 409)
        self.use("district")
        self.assertEqual(self.client.get("/api/v1/applications/queue").json(), [])
        self.use("owner")
        requirements = self.client.get(case + "/document-requirements").json()["requirements"]
        self.assertEqual(self.client.post(case + "/documents", content=b"not a pdf",
                          headers={"Content-Type": "application/pdf", "X-Document-Name": "proof.pdf",
                                   "X-Document-Type": requirements[0]["id"]}).status_code, 415)
        for item in requirements:
            if item["classification"] == "mandatory":
                result = self.upload_proof(case, item["id"])
                self.assertEqual(result.status_code, 201, result.text)
        self.assertEqual(self.client.post(case + "/submit").json()["status"], "submitted")
        self.assertEqual(self.client.post(case + "/submit").status_code, 409)
        self.use("district")
        self.assertEqual(self.client.get("/api/v1/applications/queue").json()[0]["id"], "sample")

    def test_department_rejection_requires_reason_and_reaches_applicant(self):
        case = "/api/v1/applications/sample"
        self.use("owner")
        requirements = self.client.get(case + "/document-requirements").json()["requirements"]
        for item in requirements:
            if item["classification"] == "mandatory":
                result = self.upload_proof(case, item["id"])
                self.assertEqual(result.status_code, 201, result.text)
        self.use("department")
        self.assertEqual(self.client.post(case + "/assign-to-me").status_code, 200)
        for status in ("in_review", "review_completed"):
            self.assertEqual(self.client.patch(case + "/status", json={"status": status}).status_code, 200)
        self.assertEqual(self.client.patch(case + "/status", json={"status": "rejected"}).status_code, 422)
        reason = "Mandatory evidence did not support the request."
        rejected = self.client.patch(case + "/status", json={"status": "rejected", "reason": reason})
        self.assertEqual(rejected.status_code, 200, rejected.text)
        self.assertEqual(rejected.json()["rejection_reason"], reason)
        self.assertEqual(self.client.patch(case + "/status", json={"status": "approved"}).status_code, 403)
        self.use("owner")
        self.assertEqual(self.client.get("/api/v1/applications/mine").json()[0]["rejection_reason"], reason)
        self.assertEqual(self.client.get(case + "/events").json()[-1]["note"], reason)
