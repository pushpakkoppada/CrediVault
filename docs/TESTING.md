# Foundation verification

## Bayesian module update

The focused suite `PYTHONPATH=. python -m unittest discover -s tests -p 'test_bayesian.py' -v` passed 4 tests covering posterior updates, Laplace smoothing, missing evidence and scenario evidence. Python compilation and `npm run build` (TypeScript, Vite and portable HTML) succeeded. Full backend discovery was attempted: the rule and Bayesian tests passed after a fixture compatibility fix, while database-backed test modules could not import SQLAlchemy in this workspace. The UCI benchmark and full Docker/PostgreSQL integration remain unverified.

The UCI runner's toy-data suite `PYTHONPATH=. python -m unittest discover -s tests -p 'test_uci_experiment.py' -v` verifies stratification, deterministic splitting, training-derived numeric bins, missing-value prediction and metric calculations. This does not substitute for running the experiment on the official dataset.

For the media repair, the production build, 11 frontend tests, and file-origin DOM smoke check passed. The embedded video and logo matched the uploads byte for byte and decoded successfully. A fresh visual playback test on Windows is pending. The table also includes historical foundation checks; backend and browser walkthrough results are from the earlier build. The Windows commands reproduce the checks on a local installation. The recorded PostgreSQL tests used a real, isolated PostgreSQL 16.2 server with password authentication.

| Check | Observed result |
| --- | --- |
| Production build | TypeScript compilation, Vite build and portable HTML generation succeeded with Node 24.22.3. |
| Frontend tests | 11 of 11 passed. Coverage includes the video end event, mandatory intro, session refresh, explicit replay, reduced motion, muted playback, refused autoplay, failed or stalled media, storage denial, workspace selection, disabled credential fields, dialog cancellation, service failure and retry. |
| Backend tests | 7 of 7 passed using Python 3.12.14. Tests cover liveness, failure responses, read-only role access, API contracts, migration readiness, the reporting hierarchy and rejection of an extra administrative level. |
| Migration cycle | Before migration the readiness endpoint returned 503. After migration it returned 200. A second upgrade preserved the five role rows. Alembic reported no model drift. Downgrade to base and re-upgrade succeeded in a disposable database. |
| Real HTTP checks | FastAPI served the built page. Liveness and readiness succeeded. The catalog returned five roles. A 32-byte video-range request returned 206 with the expected MP4 signature. |
| Browser walkthrough | The original intro led to the branded portal. The original build supported a replay from the portal. Both access guides opened. The full-stack status dialog showed both services connected. |
| Small screens | The portal was rendered in 320 px and 390 px wide browser frames. With scrollbars, the content widths were 305 px and 375 px. The sign-in section came first and neither view overflowed horizontally. |
| Portable build | The built portable entry opened in Chromium over HTTP. A separate file-origin DOM smoke test executed its compiled JavaScript, resolved its embedded video and logo, and verified the transition and staff option with browser storage unavailable. |
| Windows and Docker | The Compose YAML, dependencies and loopback port bindings were checked. The native Windows commands and Docker Desktop launch are documented for the student's machine. They were not executed in this Linux workspace. |

## Workspace switching and intro audio

The portable page was tested in Chromium at 320, 390, 768 and 1280 pixels. The sign-in heading, workspace selector, credential fields, access button, journey card and footer kept their positions when switching roles in both directions. The video completed with audio enabled and no in-page mute control. The status dialog reported unavailable services in the standalone preview.

## Repeat the frontend checks

From a fresh PowerShell window in the project root, run the following.

```powershell
Set-Location .\frontend
npm.cmd ci
npm.cmd test
npm.cmd run build
npm.cmd run test:preview
```

Expected results are 13 passing tests, a built `dist` directory and a successful portable-file check. The build regenerates `Open-CrediVault.html` in the project root.

## Repeat the backend checks

From a new PowerShell window in the project root, complete the native setup in the README so the virtual environment and a local development database are available. Run these commands from the indicated backend directory.

```powershell
Set-Location .\backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m alembic check
$env:CV_TEST_POSTGRES = "1"
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
Remove-Item Env:CV_TEST_POSTGRES
```

Expected results are no pending schema changes and nine passing tests. If you run the tests with the database flag unset, five offline tests run and four PostgreSQL tests are skipped. The invalid-level insert runs inside a transaction that rolls back.

## Review in a browser

1. Extract the project and open the portable HTML. In a fresh tab, allow the intro to finish. Select **Replay intro**, let playback finish, then reload. The portal should stay visible.
2. Enable reduced motion in your operating system, then open a new session. The intro should still play through to sign-in.
3. Select **Staff**, then **Preview staff access**. Check the Field Officer, District Administration, State Administration and Main Administrator descriptions. Press Escape to close the guide.
4. Resize to a phone width. The sign-in controls should appear above the journey card.
5. Open **System status** in the file preview, then open it on the full-stack site. The standalone file reports unavailable services. A migrated, connected full stack reports two connected services.

Registration tests exercise the public endpoint, duplicate email and mobile checks, stored password hash, consent and pending status. UI tests cover offline submission, password confirmation and the server-backed success state. A production SMS provider and eligibility decisions remain later modules.

## Public home page update

The public home route and responsive navigation were added after the checks above. TypeScript compilation, Vite production build and standalone HTML generation succeeded on 20 November 2026. The updated home page was not separately walked through in a browser during this change.

The seven loan category routes, shared navigation behavior and EMI estimate were added after the checks above. TypeScript compilation, Vite production build and standalone HTML generation succeeded on 20 November 2026. A browser walkthrough was not run for these pages.

The dedicated EMI Calculator and shared EMI calculation helper were added on 20 November 2026. The production build was run after this change. No browser walkthrough or tests were run for this page.

Local applicant and staff demo portals, supporting-document uploads, private file storage and staff document review were added on 21 November 2026 with migration `0007_application_documents`. Python source compilation and the TypeScript production build succeeded. No tests or browser walkthrough have been run for this milestone.

The hero logo card and evidence badge were separated, and the dedicated searchable FAQ page was added on 20 November 2026. The badge placement was refined on 20 November 2026 to sit to the right at wider widths and below the logo on narrow phones. Production build and portable HTML generation succeeded. No browser walkthrough or tests were run for these changes.

Sign-in, server-managed sessions, role checks and the staff provisioning command were added with migration `0003_auth_sessions`. Mobile verification, applicant password recovery and migration `0004_otp_challenges` were added on 20 November 2026. TypeScript production build and Python source compilation succeeded. No tests or browser walkthrough were run for these authentication changes.

Applicant-owned application submission and tracking, staff queue access, reviewer self-assignment, application history and migrations `0005_loan_applications` and `0006_review_assignment_audit` were added on 20 November 2026. TypeScript production build, portable HTML generation and Python source compilation succeeded. No tests or browser walkthrough were run for this workflow.

## Purpose-driven document checklist milestone 1

The first dynamic checklist milestone adds rule generation for all seven loan categories, structured purpose/context capture, an authenticated preview API and an application-specific checklist API. The targeted rule suite `python -m unittest tests.test_document_rules` passed 8 cases, including home purchase versus renovation, domestic versus overseas study, new versus used vehicle, tenant-farmer alternatives, student income handling and business constitution. Python source compilation succeeded and `npm run build` completed with TypeScript, Vite and portable HTML generation. The full backend suite was not run in this workspace because SQLAlchemy is not installed here; the Docker image installs backend dependencies. Migration `0012_doc_context` and authenticated API behavior still need verification in the user's local Compose environment.

## Per-proof upload controls and applicant cancellation

The applicant workspace now renders a separate file input and submit action for every applicable generated requirement, and displays uploaded files under their matching requirement. Applicant cancellation adds status `cancelled`, a secured owner-only endpoint, a history event, upload closure and an exclusion from the active staff queue. The targeted 8 document-rule unit tests passed; Python compilation and the frontend production build passed. Database-backed migration and cancellation API checks remain pending execution in Docker.

## Forward-chaining expert-system first implementation

Added a standard-library forward-chaining engine with working memory, priority/specificity conflict resolution, deterministic tie-breaking and explanation records. Seven focused tests cover chaining, conflict resolution, missing and rejected mandatory evidence, non-persistence of income what-if scenarios, and a human-review outcome. `PYTHONPATH=. python -m unittest discover -s tests -p 'test_expert_system.py' -v` passed all 7 tests. `python -m compileall -q app migrations/versions` and `npm run build` succeeded. The Docker/PostgreSQL API integration and browser workflow have not yet been exercised. The assessment is evidence and configured-threshold decision support only; Bayesian reasoning and dataset-based evaluation remain future work.
