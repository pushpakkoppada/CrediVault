"""Generate a private sign-in export for the CrediVault territory directory."""
from argparse import ArgumentParser
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
from secrets import token_urlsafe
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.staff_directory import DEMO_ROOT, DemoApplicant, demo_applicants, load_directory


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--applicants", action="store_true", help="Generate the 10,000 demo applicant logins.")
    arguments = parser.parse_args()
    snapshot, directory = load_directory()
    DEMO_ROOT.mkdir(exist_ok=True)
    export = DEMO_ROOT / ("applicant-logins.json" if arguments.applicants else "staff-logins.json")
    hashes_file = DEMO_ROOT / ("applicant-password-hashes.json" if arguments.applicants else "password-hashes.json")
    if export.exists() or hashes_file.exists():
        raise SystemExit("Directory credentials already exist. Existing passwords were preserved.")
    accounts = []
    hashes = {}
    identities = demo_applicants() if arguments.applicants else directory
    for account in identities.values():
        password = token_urlsafe(24)
        hashes[account.email] = sha256(password.encode()).hexdigest()
        entry = asdict(account)
        if isinstance(account, DemoApplicant):
            entry.update(role_code="applicant", role_title="Applicant")
        else:
            entry["role_title"] = account.role_title
        accounts.append({**entry, "password": password})
    with export.open("x", encoding="utf-8") as file:
        json.dump({"snapshot": snapshot["snapshot"], "accounts": accounts}, file, indent=2, ensure_ascii=False)
    with hashes_file.open("x", encoding="utf-8") as file:
        json.dump(hashes, file)
    print(f"Generated {len(accounts)} demo accounts. Export saved to {export}.")


if __name__ == "__main__":
    main()
