"""Territory directory and isolated sign-in for generated demonstration accounts."""
from dataclasses import asdict, dataclass
from datetime import timedelta
from functools import lru_cache
from hashlib import sha256
from hmac import compare_digest
import json
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

from .config import ROOT
from .demo_names import regional_name

DEMO_EMAIL_SUFFIX = "@staff.credivault.example.com"
DEMO_APPLICANT_EMAIL_SUFFIX = "@applicant.credivault.example.com"
DEMO_EMAIL_SUFFIXES = (DEMO_EMAIL_SUFFIX, DEMO_APPLICANT_EMAIL_SUFFIX)
DEMO_SESSION_PREFIX = "demo."
DEMO_SESSION_LIFETIME = timedelta(hours=8)
DEMO_ROOT = ROOT / ".credivault-demo"
ROLES = {
    "field_officer": "Field Officer",
    "district_admin": "District Administrator",
    "state_admin": "State Administrator",
    "main_admin": "Main Administrator",
}
ROLE_ORDER = {role: index for index, role in enumerate(reversed(ROLES))}


@dataclass(frozen=True)
class DirectoryOfficer:
    name: str
    email: str
    role_code: str
    state_code: int | None = None
    state_name: str | None = None
    district_code: int | None = None
    district_name: str | None = None
    subdistrict_code: int | None = None
    subdistrict_name: str | None = None
    reports_to: str | None = None

    @property
    def role_title(self) -> str:
        return ROLES[self.role_code]


@dataclass(frozen=True)
class DemoApplicant:
    name: str
    email: str
    state_code: int
    state_name: str
    district_code: int
    district_name: str
    subdistrict_code: int
    subdistrict_name: str


def login_id(level: str, code: int = 0) -> str:
    return f"{level}-{code or 'india'}{DEMO_EMAIL_SUFFIX}"


@lru_cache(maxsize=1)
def load_directory() -> tuple[dict, dict[str, DirectoryOfficer]]:
    snapshot = json.loads((ROOT / "backend" / "data" / "lgd_regions.json").read_text(encoding="utf-8"))
    states = {code: (name, kind) for code, name, kind in snapshot["states"]}
    districts = {code: name for code, _, name in snapshot["districts"]}
    main = DirectoryOfficer("Asha Kapoor", login_id("main"), "main_admin")
    officers = [main]
    for code, (name, kind) in states.items():
        if kind == "S":
            email = login_id("state", code)
            officers.append(DirectoryOfficer(regional_name(code, 0, 0, email), email, "state_admin",
                                             code, name, reports_to=main.email))
    for code, state, name in snapshot["districts"]:
        state_name, kind = states[state]
        email = login_id("district", code)
        supervisor = login_id("state", state) if kind == "S" else main.email
        officers.append(DirectoryOfficer(regional_name(state, code, 0, email), email, "district_admin",
                                         state, state_name, code, name, reports_to=supervisor))
    for code, district, state, name in snapshot["subdistricts"]:
        email = login_id("field", code)
        officers.append(DirectoryOfficer(regional_name(state, district, code, email), email, "field_officer",
                                         state, states[state][0], district, districts[district],
                                         code, name, login_id("district", district)))
    return snapshot, {officer.email: officer for officer in officers}


@lru_cache(maxsize=1)
def demo_applicants() -> dict[str, DemoApplicant]:
    snapshot, _ = load_directory()
    states = {code: name for code, name, _ in snapshot["states"]}
    districts = {code: name for code, _, name in snapshot["districts"]}
    subdistricts = snapshot["subdistricts"]
    accounts = {}
    for number in range(1, 10_001):
        code, district, state, subdistrict = subdistricts[(number - 1) % len(subdistricts)]
        email = f"applicant-{number:05d}{DEMO_APPLICANT_EMAIL_SUFFIX}"
        name = regional_name(state, district, code, email)
        accounts[email] = DemoApplicant(name, email, state, states[state], district, districts[district], code, subdistrict)
    return accounts


def location_options(snapshot: dict, state: int | None, state_ids: set, district_ids: set) -> dict:
    return {
        "states": [{"code": code, "name": name} for code, name, _ in sorted(snapshot["states"], key=lambda row: row[1])
                   if code in state_ids],
        "districts": [{"code": code, "name": name} for code, parent, name in sorted(snapshot["districts"], key=lambda row: row[2])
                      if code in district_ids and state is not None and parent == state],
    }


def applicant_directory_page(state: int | None, district: int | None, query: str, offset: int, limit: int) -> dict:
    snapshot, _ = load_directory()
    applicants = list(demo_applicants().values())
    state_ids = {applicant.state_code for applicant in applicants}
    district_ids = {applicant.district_code for applicant in applicants}
    needle = query.strip().casefold()
    entries = [
        applicant for applicant in applicants
        if (state is None or applicant.state_code == state)
        and (district is None or applicant.district_code == district)
        and (not needle or any(needle in value.casefold() for value in (
            applicant.name, applicant.email, applicant.state_name, applicant.district_name, applicant.subdistrict_name,
        )))
    ]
    return {
        "snapshot": snapshot["snapshot"], "total": len(entries), "applicants": [asdict(row) for row in entries[offset:offset + limit]],
        **location_options(snapshot, state, state_ids, district_ids),
    }


def directory_page(scope: DirectoryOfficer | None, role: str | None, state: int | None,
                   district: int | None, query: str, offset: int, limit: int,
                   *, assigned_territory: dict | None = None) -> dict:
    snapshot, officers = load_directory()
    entries = list(officers.values())
    if assigned_territory:
        entries = [officer for officer in entries
                   if all(getattr(officer, key) == code for key, code in assigned_territory.items())]
    elif scope and scope.role_code == "field_officer":
        entries = [scope]
    elif scope and scope.role_code == "district_admin":
        entries = [officer for officer in entries if officer.district_code == scope.district_code]
    elif scope and scope.role_code == "state_admin":
        entries = [officer for officer in entries if officer.state_code == scope.state_code]
    state_ids = {officer.state_code for officer in entries}
    district_ids = {officer.district_code for officer in entries}
    if state is not None:
        entries = [officer for officer in entries if officer.state_code == state]
    if district is not None:
        entries = [officer for officer in entries if officer.district_code == district]
    role_counts = {code: 0 for code in ROLES}
    for officer in entries:
        role_counts[officer.role_code] += 1
    if role:
        entries = [officer for officer in entries if officer.role_code == role]
    needle = query.strip().casefold()
    if needle:
        entries = [officer for officer in entries if any(
            needle in text.casefold() for text in (officer.name, officer.email, officer.state_name or "",
                                                   officer.district_name or "", officer.subdistrict_name or "")
        )]
    entries.sort(key=lambda officer: (ROLE_ORDER[officer.role_code], officer.state_name or "",
                                       officer.district_name or "", officer.subdistrict_name or ""))
    return {
        "snapshot": snapshot["snapshot"],
        "total": len(entries),
        **location_options(snapshot, state, state_ids, district_ids),
        "officers": [{**asdict(officer), "role_title": officer.role_title} for officer in entries[offset:offset + limit]],
        "role_counts": role_counts,
    }


class DemoSessions:
    """Local-only staff directory and applicant preview sessions."""

    def __init__(self):
        self._sessions: dict[str, tuple[DirectoryOfficer | DemoApplicant, float]] = {}
        self._lock = Lock()

    def password_hashes(self, applicant: bool) -> dict[str, str]:
        filename = "applicant-password-hashes.json" if applicant else "password-hashes.json"
        try:
            return json.loads((DEMO_ROOT / filename).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}

    def login(self, email: str, password: str) -> tuple[DirectoryOfficer | DemoApplicant, str] | None:
        # Demo passwords are generated from 192 random bits. The local file stores only hashes.
        applicant = email.endswith(DEMO_APPLICANT_EMAIL_SUFFIX)
        expected = self.password_hashes(applicant).get(email, "")
        supplied = sha256(password.encode("utf-8")).hexdigest()
        if not compare_digest(supplied, expected or "0" * 64) or not expected:
            return None
        account = demo_applicants().get(email) if applicant else load_directory()[1].get(email)
        if account is None:
            return None
        token = DEMO_SESSION_PREFIX + token_urlsafe(32)
        now = monotonic()
        with self._lock:
            self._sessions = {key: value for key, value in self._sessions.items() if value[1] > now}
            self._sessions[sha256(token.encode()).hexdigest()] = (account, now + DEMO_SESSION_LIFETIME.total_seconds())
        return account, token

    def get(self, token: str) -> DirectoryOfficer | DemoApplicant | None:
        with self._lock:
            entry = self._sessions.get(sha256(token.encode()).hexdigest())
            return entry[0] if entry and entry[1] > monotonic() else None

    def revoke(self, token: str) -> None:
        with self._lock:
            self._sessions.pop(sha256(token.encode()).hexdigest(), None)
