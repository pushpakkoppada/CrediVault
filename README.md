# CrediVault

**Smart Loan Eligibility Expert System**  
Smart Lending. Secure Decisions.

## Open the foundation preview on Windows

1. Right-click the downloaded ZIP, choose **Extract All**, then open the extracted **CrediVault** folder.
2. Double-click **Open-CrediVault.html**. Open it in Chrome or Edge. The HTML includes the application code, fonts, logo artwork and intro video, so it can also be opened by itself.
3. Explore the public home page and its sections. Choose **Login** or **Get Started** to open the portal. The 5.5-second intro plays before sign-in. If the browser requires a click for audio, select **Play introduction**. From the portal, switch between **Applicant** and **Staff** and use **Replay intro** to watch the film again.

The file preview works without installing development software. The uploaded WhatsApp MP4 is packaged byte-for-byte as `frontend/public/brand/credivault-intro.mp4` to keep the existing web address stable. The home page includes About, Loans, How It Works, Eligibility, Eligibility, Expert System, an FAQ preview and Contact sections. Each of the seven loan category cards opens a dedicated information page with category-specific purpose, eligibility topics, example documents, income and verification guidance, plus an optional EMI estimate. The **EMI Calculator** and searchable **FAQs** pages are available from the navigation. Enter the provider's annual rate and a tenure in months or years to see estimated monthly EMI, total repayment and interest; zero-interest estimates are supported. Rates are not prefilled, and the estimate is informational only, excludes fees and does not assess eligibility or guarantee approval. The full-stack site supports applicant and staff sign-in; the portable preview keeps sign-in disabled while sample registration remains available. Applicants can select **Sign up** on the sign-in page. New accounts can sign in immediately with their email and password. Opening **System status** in the standalone file shows both services as **Unavailable** until you open the full-stack site instead. If your browser restricts local media, you can also serve the built frontend with Python from the project root.

```powershell
py -3 -m http.server 5173 --bind 127.0.0.1 --directory .\frontend\dist
```

Open `http://127.0.0.1:5173`. Press Ctrl+C in PowerShell to stop this preview.

## Applicant sign up

After the intro, choose **Applicant** and select **Sign up** on the sign-in page. The portable HTML lets you try the form with sample details. It discards entries without sending them to a server. To save a registration, open the full-stack portal after following either setup below.

The form collects a name, an Indian mobile number, email address, password, confirmation and consent. The API records the applicant role, a salted password hash and the consent time. A new account is active immediately after successful registration. Applicants can sign in with their email and password. Public registration is for applicants only.

Staff accounts are created by an authorized operator from the full-stack project root using `docker compose exec web python -m app.provision_staff`. The script requests the staff details and password interactively; it does not create default credentials. Sessions are stored server-side with only a hash of the random browser token, expire after eight hours, and are revoked on sign-out. For an HTTPS deployment, set `SESSION_COOKIE_SECURE=true` in `.env` before starting the application. The local Docker preview uses HTTP and leaves this setting false.

After sign-in, an applicant can submit a loan application and track its review status and history. The initial form stores the loan category, requested amount, term, purpose, income source and the applicant's consent to share these details with authorized staff. Applicants can attach up to five PDF, JPG or PNG supporting documents per application, up to 10 MB each. Files are stored outside the public web directory; downloads require access to that application. Assigned staff can accept a document or request a replacement with a note. Staff can take an unassigned application for review; assigned cases are only shown to their reviewer. Status changes are recorded in an application timeline. Review completion is not an approval or lending decision.

When upgrading an existing native installation, install the updated backend requirements and run `alembic upgrade head` using the project virtual environment. Migrations add applicant and staff accounts, authentication sessions, application review history and supporting-document metadata. Migration 0010 removes the retired one-time-code table. Docker Compose applies them on startup and persists private uploaded files in its own volume. The email-validator dependency validates email addresses on the server.

## What this milestone delivers

| Part | Implementation |
| --- | --- |
| Public site | Responsive navigation, original CrediVault logo, public home page, seven dedicated loan category pages, category-specific application guidance, informational category estimates, a dedicated EMI calculator and searchable FAQs. |
| Portal | React, TypeScript, Vite, Tailwind CSS, React Router, Sora and Inter. The original horizontal logo appears in the header. The stacked artwork is used on the home page. |
| Authentication | Applicant/staff sign-in with passwords, applicant registration, eight-hour server-managed sessions, sign-out and server-side role checks. Staff account provisioning is interactive and restricted to the local operator. |
| Protected workspaces | Applicant-owned applications, status tracking, history and private document uploads; staff review queue with self-assignment, document review and an audit timeline. No automated approval or credit score is produced. |
| Rule-based assessment | A standard-library forward-chaining engine derives evidence states, resolves competing rules by priority and specificity, and returns fired-rule explanations and missing information. It only uses recorded facts and configured category policy. |
| Bayesian illustration | A standard-library categorical Naive Bayes model shows a synthetic posterior, evidence coverage and class likelihoods. The staff-only what-if can vary selected facts without saving. It is an educational illustration, not credit scoring or a lending decision. See [`docs/SYNTHETIC_DATA.md`](docs/SYNTHETIC_DATA.md). |
| UCI benchmark | A reproducible script evaluates a categorical Naive Bayes classifier on the UCI Credit Approval dataset. Download the original `crx.data` from the [official UCI page](https://archive.ics.uci.edu/dataset/27/credit+approval) into `backend/data/`, then run `python .\scripts\run_uci_credit_approval_experiment.py --output .\data\uci_credit_approval_metrics.json` from `backend`. Results are not included until computed from that source file. |
| Intro | Supplied 1696 × 956 MP4, 5.5 seconds. Playback starts with the original audio. Only the natural end opens sign-in. A Play introduction button appears if the browser requires a click for sound. |
| API | FastAPI with Pydantic response models. Axios reads service status from the same origin. |
| Database | PostgreSQL, SQLAlchemy and Alembic migrations through `0020_application_rejection`; supports roles, accounts, applications, audit history and private document metadata. |
| Review tools | A project help dialog, live API and database checks, source tests and a built preview. |

TypeScript keeps portal choices and component inputs consistent. The web build uses hash routes so the preview also runs on a simple static server. The local HTML entry uses an in-memory router. A per-tab session flag records completion of the intro. Reduced-motion settings remove the transition delay. Replay is available from the portal after completion.

## Run the full stack with Docker Desktop

This optional route runs PostgreSQL and FastAPI locally. FastAPI also serves the built frontend. Open PowerShell **inside the extracted CrediVault folder**, beside `compose.yaml`.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Set `POSTGRES_PASSWORD` to a new local development password, then save the file. The same root configuration is used by the database and API. Keep this file private. On the first database start, PostgreSQL creates its development user and database from these settings.

```powershell
docker compose up --build
```

Open `http://127.0.0.1:8000`. **System status** should show **Connected** for both services. The migration runs before the API starts. The frontend opens at `/`, and the API reference is at `/docs`. In a second PowerShell window at the project root, you can check the API directly.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health/ready
Invoke-RestMethod http://127.0.0.1:8000/api/v1/roles | Format-Table
```

Expected results are `service = credivault`, `status = ready`, and five role rows. Use `docker compose down` to stop the containers and retain the database volume.

## Deploy on Ubuntu with Docker and Supabase

Install Docker Engine and the Docker Compose plugin from the [Ubuntu installation guide](https://docs.docker.com/engine/install/ubuntu/). Upload and extract the project archive. Transfer your existing `.env` and `.env.supabase` privately using SSH/SCP into the extracted `CrediVault` directory. The archive contains example files only.

From the extracted project directory on Ubuntu:

```bash
chmod 600 .env .env.supabase
sudo docker compose --env-file .env --env-file .env.supabase -f compose.supabase.yaml up -d --build
curl --fail http://127.0.0.1:8000/api/v1/health/ready
```

The container builds the frontend and applies any pending migrations to the configured Supabase database. Reusing the same Supabase project preserves its accounts and applications. The existing Gemini key and model are passed to the server.

For private access, run `ssh -N -L 8002:127.0.0.1:8000 USER@SERVER_IP` on your computer and open `http://127.0.0.1:8002/`. For a public site, point an HTTPS reverse proxy at `127.0.0.1:8000` and set `SESSION_COOKIE_SECURE=true` in `.env.supabase` before recreating the container.

Native Windows uploads in `uploads/` and feedback and member records in `.credivault-local/workspace.sqlite3` require a separate private transfer into the container's persistent document volume. Use a consistent SQLite backup for the feedback and member database and preserve upload filenames exactly. Generated sample login credentials are limited to the local demo workflow.

## Run natively with Supabase PostgreSQL (no Docker)

CrediVault can run directly on Windows with Python while Supabase hosts PostgreSQL. Docker is not required for this setup. In Supabase, select **Connect → Direct (connection string) → Session pooler**, then use the displayed host and username. The free-plan session pooler uses IPv4 on port `5432`. Keep your database password private.

From the CrediVault project root, create a separate cloud configuration file and edit it:

```powershell
Copy-Item .env.supabase.example .env.supabase
notepad .env.supabase
```

Set `POSTGRES_HOST` and `POSTGRES_USER` to the values shown in Supabase. Set `POSTGRES_PORT=5432`, `POSTGRES_DB=postgres`, `POSTGRES_PASSWORD` to your database password, and `POSTGRES_SSLMODE=require`. The app reads `.env.supabase` after `.env`, so the cloud values take precedence without overwriting your local settings. SQLAlchemy/Psycopg safely handles special characters in the password.

Stop any old CrediVault containers from Docker Desktop so port `8000` is free. Then run the backend directly:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
Set-Location .\backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. The built frontend is included in the project package, so Node is not needed just to run it. The database migration should reach `0020_application_rejection`; check readiness at `/api/v1/health/ready`. Supabase starts as a separate empty database: existing records in local PostgreSQL are not copied. Uploaded files are stored on this computer, not in Supabase Storage.

## Develop with native Windows tools

Use Python 3.12, Node.js 22.12+ or 24, and a local PostgreSQL 16 database for this route. Skip components already installed. The prebuilt file preview above requires none of them.

### Prepare the database once

From the project root, copy and edit `.env` as shown above. If you already have a development database, set the host, port, name, user and password to match it. For a fresh PostgreSQL installation, the following commands create the default database and role. Run them once in PowerShell with PostgreSQL's bin directory on PATH. The password prompt should receive the same value you put in `.env`.

```powershell
psql -h 127.0.0.1 -U postgres -d postgres -c "CREATE ROLE credivault LOGIN"
psql -h 127.0.0.1 -U postgres -d postgres -c "\password credivault"
createdb -h 127.0.0.1 -U postgres -O credivault credivault
```

### Run the API

Start in the project root. Calling the virtual environment's Python directly works without activating a PowerShell script.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\backend\requirements-dev.txt
Set-Location .\backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` for the bundled UI. An unreachable database or missing migration yields HTTP 503 from readiness. Liveness still returns HTTP 200. Run `..\.venv\Scripts\python.exe -m alembic current` from `backend` to check the installed revision.

### Edit the frontend

In a second PowerShell window, start at the project root.

```powershell
Set-Location .\frontend
npm.cmd ci
npm.cmd run dev
```

Open the local URL printed by Vite. The development server forwards `/api` to `127.0.0.1:8000`. To refresh the distributable frontend and the double-click preview after edits, run `npm.cmd run build` inside `frontend`.

## Source map

Paths below are relative to the extracted CrediVault folder.

| Path | Purpose |
| --- | --- |
| `frontend/src/App.tsx` | Intro gate, session flag and portal routes |
| `frontend/src/components/Intro.tsx` | Video playback with sound and playback recovery |
| `frontend/src/components/Portal.tsx` | Sign-in and workspace selection |
| `frontend/src/components/Workspace.tsx` | Protected applicant application form, tracking list and staff review queue |
| `frontend/src/components/EmiCalculatorPage.tsx` | Dedicated informational EMI calculator |
| `frontend/src/components/FaqPage.tsx`, `frontend/src/content/faqs.ts` | Searchable FAQ page and answer content |
| `frontend/src/components/SystemStatus.tsx` | Axios health probes and retry handling |
| `frontend/src/components/Modal.tsx` | Native dialogs, keyboard dismissal and focus return |
| `frontend/src/content/guide.ts` | Applicant journey and four staff role descriptions |
| `frontend/src/styles.css` | Brand tokens, fonts, layout and responsive styles |
| `frontend/public/brand/` | Both supplied PNGs and the original MP4 |
| `frontend/scripts/portable-preview.mjs` | Builds the double-click HTML from production JS and CSS |
| `backend/app/config.py` | Environment settings and PostgreSQL connection |
| `backend/app/auth.py` | Password verification, login sessions and role checks |
| `backend/app/provision_staff.py` | Interactive local staff account provisioning |
| `backend/app/main.py` | API contracts, health checks and static frontend serving |
| `backend/app/models.py` | SQLAlchemy role model and database constraints |
| `backend/app/expert_system.py` | Forward-chaining rule engine, working memory and conflict resolution |
| `backend/app/assessment.py` | Application facts, rule base, explanations and what-if assessment |
| `backend/migrations/versions/0005_loan_applications.py` | Applicant submissions and staff review status storage |
| `backend/migrations/versions/0006_review_assignment_audit.py` | Reviewer assignment and application event history |
| `backend/migrations/versions/0007_application_documents.py` | Private supporting-document metadata and review status |
| `backend/migrations/versions/0008_review_policies.py` | Main Administrator income-threshold policies |
| `backend/migrations/versions/0009_assessment_history.py` | Persistent assessment snapshots |
| `backend/migrations/versions/0010_remove_otp.py` | Removes retired OTP storage |
| `backend/migrations/versions/0001_role_catalog.py` | Baseline schema and role records |
| `backend/migrations/versions/0003_auth_sessions.py` | Staff accounts and server-managed login sessions |
| `backend/tests/test_foundation.py`, `frontend/src/test/` | Repeatable tests |
| `docs/TESTING.md` | Verification results and PowerShell test commands |
| `docs/PROGRESS.md` | Milestone decisions and the next review point |

## Public API

| Method and path | Success response | Failure behavior |
| --- | --- | --- |
| `POST /api/v1/registrations` | 201 with `created`; account is immediately active | 409 duplicate contact details, 422 invalid registration, 429 busy, 503 database unavailable |
| `GET /api/v1/health/live` | 200 with `status: ok` | Independent of database access |
| `GET /api/v1/health/ready` | 200 with `status: ready` after checking the revision and expected roles | 503 if the database, baseline revision or role set is unavailable |
| `GET /api/v1/roles` | 200 with public role titles, codes, levels and parents | 503 if the database or table is unavailable |
| `POST /api/v1/auth/login` | 200 with public identity and HttpOnly session cookie | 401 invalid details or workspace, 429 rate limit |
| `POST /api/v1/auth/logout` | 204 and session revocation | Clears the browser cookie |
| `GET /api/v1/auth/me` | 200 with signed-in identity and role | 401 if session is missing, expired or revoked |
| `GET /api/v1/workspaces/applicant` | 200 for applicant sessions | 401 unauthenticated, 403 wrong role |
| `GET /api/v1/workspaces/staff` | 200 for provisioned staff sessions | 401 unauthenticated, 403 wrong role |
| `POST /api/v1/applications` | 201 with the applicant's submitted application | 401 unauthenticated, 403 wrong role, 422 invalid details |
| `GET /api/v1/applications/mine` | The signed-in applicant's own applications | 401 unauthenticated, 403 wrong role |
| `GET /api/v1/applications/queue` | Up to 100 applications for authenticated staff | 401 unauthenticated, 403 wrong role |
| `PATCH /api/v1/applications/{id}/status` | Updated staff review status and queue item | 401 unauthenticated, 403 wrong role, 404 unknown application, 409 invalid transition |
| `POST /api/v1/applications/{id}/assign-to-me` | Assigns an unassigned application to the signed-in staff member | 401 unauthenticated, 403 wrong role, 404 unknown application, 409 already assigned |
| `POST /api/v1/applications/{id}/assessment` | Stores an explainable rule assessment with fired rules and missing evidence | Staff access and application assignment checks |
| `POST /api/v1/applications/{id}/assessment/what-if` | Compares a temporary reported-income scenario without saving it | Staff access and application assignment checks |
| `GET /api/v1/applications/{id}/events` | Authorized application history for its owner or staff | 401 unauthenticated, 404 unknown or non-owned applicant record |

The role catalog is read-only through the API. Applicant registration activates accounts immediately. Applicants use email and password to sign in. OTP verification and password recovery have been removed. Contact an administrator to reset a forgotten password. Staff access is provisioned locally, and no staff credentials are seeded by default.


