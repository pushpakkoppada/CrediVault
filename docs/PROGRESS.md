# CrediVault milestone record

## Starting point

The supplied materials were the project brief, a horizontal logo, a stacked logo and a finished intro video. The first implementation milestone establishes the project structure and uses those assets in a working preview.

## Foundation delivered

- React and FastAPI have separate source directories. The normal full-stack entry point serves the compiled frontend and API from one origin.
- The original video leads to a branded sign-in preview. The horizontal logo is the default header artwork. Both original logo files are included. The film supplies its own animated reveal.
- A PostgreSQL migration creates one applicant role and exactly four administrative levels. The reference table describes reporting lines.
- Health, readiness and role catalog endpoints provide a small integration surface for the next modules.
- The portal displays real service responses. The offline preview contains public workflow information and accepts no credentials.

| Role | Administrative level | Reports to |
| --- | --- | --- |
| Applicant | Outside the hierarchy | — |
| Field Officer | 1 | District Administration |
| District Administration | 2 | State Administration |
| State Administration | 3 | Main Administrator |
| Main Administrator | 4 | — |

## Intro and logo repair

The portable HTML now includes the supplied horizontal artwork and the newly supplied 5.5-second film. The hosted application loads the same bytes from its brand folder. Completion is recorded only after the film ends. Playback errors and autoplay restrictions show recovery controls.

## Applicant sign up

Applicants can register from the sign-in portal and use their password immediately. Staff accounts cannot be created through the applicant form.

## Public home and shared navigation

The root route now opens a public landing page with responsive navigation and sections for About, loan categories, application steps, eligibility, verification, the explainable rule system, FAQs and contact. Login and Get Started lead to the existing portal. The intro remains in front of sign-in, and applicant registration remains available there. The page uses the supplied logo files and avoids unverified rate, lender or approval claims.

## Loan category information pages

Seven dedicated pages are available from the public home page. Each describes the category purpose, general eligibility topics, example supporting documents, income information and verification. Each page includes an informational EMI estimate with no preselected rate. Application CTAs return to the existing applicant portal.

## Dedicated EMI Calculator

The public navigation, home hero and category pages link to a standalone EMI Calculator. It accepts principal, annual interest rate and tenure in months or years, supports a zero rate, and shows estimated monthly EMI, total repayment and total interest. No rate is prefilled. The page explains the calculation and states that it excludes fees and does not determine eligibility or guarantee approval.

## FAQ page and home hero layout

A dedicated FAQ route provides search and topic filters for applications, review, EMI calculations and system status. The home page keeps a short FAQ preview and links to the full page. The evidence-led review badge sits to the right of the logo card on wider screens, and below it on narrow phones. The logo is offset slightly lower without hiding its wordmark.

## Sign-in and role access

Applicants create an account with their name, contact details and password, then can sign in immediately. OTP verification and OTP password reset have been removed. Existing applicant accounts can sign in without a verification step. Forgotten passwords are reset by an authorized CrediVault administrator. Staff accounts are provisioned interactively by an authorized local operator. The API creates an eight-hour server-side session, stores only the token hash, rate-limits sign-in attempts per client address, revokes sessions on sign-out, and checks the account's current role on protected workspace endpoints. The browser cookie is HttpOnly and SameSite=Strict; HTTPS deployments must set SESSION_COOKIE_SECURE=true.

## Protected application workflow

Migrations `0005_loan_applications` and `0006_review_assignment_audit` add applicant-owned submissions, self-assignment for staff and append-only application history. Applicants can submit applications and see only their own records and history. Staff can view unassigned applications and cases assigned to themselves, take an unassigned case, then move it through submitted, in review, information requested and review completed. Assignment and status changes record the staff name, role and time. The form does not collect government ID numbers or documents. It does not calculate an eligibility score or make an approval decision; review completion is not approval.

## Local demo portals and supporting documents

The local sign-in portal now has separate applicant and staff demo workspaces. They use sample data, do not create sessions and do not save changes. Migration `0007_application_documents` adds private metadata for applicant-uploaded supporting files. Applicants can attach up to 30 PDF, JPG or PNG files per application, up to 10 MB per file, and label each upload by generated proof type. Migration `0011_document_requirements` adds proof labels and the document timestamp required by the API model. Migration `0012_doc_context` stores purpose and applicant factors. Migration `0013_app_cancel` adds applicant cancellation. Migrations `0014_doc_versions` and `0015_doc_policies` add document versions and administrator requirement policies. Readiness expects migration `0015_doc_policies`. The ORM maps review assignment fields to applications, not uploaded documents. The API checks file signatures and ownership, stores random filenames outside the public web directory, and streams downloads only to an authorized applicant or staff reviewer. A staff member must take the case before marking a document accepted or requesting a replacement with an optional note. Docker Compose persists files in a dedicated volume. Documents do not automate eligibility or approval decisions.

## Evidence readiness assessment

Staff can run versioned IF–THEN checks from the live review queue. The assessment reads the current application and document review statuses and explains which evidence needs attention. It reports manual review while verified credit and lender criteria are unavailable. Results are computed on request. A production SMS provider and human decision recording remain future milestones.

## Configurable review policies

The Main Administrator can set a minimum self-reported monthly income threshold for each loan category. Policy versions are recorded, and staff assessments explain whether the current income meets that configured threshold. The result remains informational and requires human review. Verified income criteria and any lender policy still need to be supplied by an authorized institution.

## Assessment history

Each staff assessment is stored with its result, explanations, assessor and rule-set version. Staff can review up to the 20 most recent assessments for an application. A new database migration adds the history table.

## Password-based applicant registration

Applicant sign-up creates an active account after validating the entered password and confirmation. No one-time code is generated or requested. Password recovery is handled by an administrator. The migration removes the retired OTP challenge table while preserving applicant records.

## Purpose-driven document checklist — milestone 1

The application form asks for a structured purpose and applicant circumstances before it previews an explainable checklist. Rules cover all seven loan categories and classify each item as Mandatory, Conditional, Optional or Not Applicable. Purpose choices distinguish home purchase/construction/renovation/balance transfer, domestic/overseas education, new/used vehicles, business use and constitution, agriculture purpose and land status, and medical treatment. Applicant type, age, co-applicant, guarantor and collateral context influence the result. Migration `0012_doc_context` stores the answers with the application; authenticated preview and application checklist APIs use rule set `document-rules-1.0`. Applicants can only upload a proof type in their generated checklist. This milestone provides explainable example rules, not an authorized lender policy. OCR, document versioning, verification history, role-specific review dashboards and administrator-configurable policies remain later milestones.

## Per-proof upload controls and applicant cancellation

The applicant document panel now places a file picker and upload action inside each applicable requirement card; Not Applicable proofs have no upload action. Uploaded files and review actions are shown under their matching proof. Applicants can cancel their own application before review is completed. Cancellation changes status, creates a `status_changed` history event, closes further uploads, and removes the cancelled case from the active staff queue. Migration `0013_app_cancel` extends the application status constraint.

## Document versions and review history

Migration `0014_doc_versions` assigns each uploaded proof a version number and links it to the version it replaces. Earlier files remain available for authorized download, while staff review actions apply only to the latest version. Each accept or replacement request records the reviewer, role, prior and new status, note, and timestamp; applicant and authorized staff views show that history. Existing document metadata is preserved. Earlier review actions that were overwritten before this milestone cannot be reconstructed; the new history records decisions from migration `0014` onward.

## Administrator-configurable proof requirements

Migration `0015_doc_policies` adds Main Administrator-only controls to classify each proof under each loan category as Mandatory, Conditional, Optional or Not applicable. A saved category setting overrides the example rule across purposes and applicant circumstances; administrators can restore the context-based default at any time. Applicant previews, application checklists and upload validation use the same effective setting. Not Applicable proofs are removed from applicant responses and have no upload control.

## Forward-chaining expert system — first implementation

`backend/app/expert_system.py` now provides explicit rule objects, working memory, iterative forward chaining, conflict resolution by priority and specificity, and deterministic tie-breaking. `backend/app/assessment.py` maps application facts and current mandatory-document versions into the rule base, returns fired rule IDs, explanations, missing/unverified evidence and an officer-facing recommendation. Configured income thresholds are checked against self-reported income and are never treated as verified income or an approval decision. A staff what-if endpoint and workspace control can temporarily change reported monthly income; the scenario is not persisted.

## Bayesian reasoning — illustrative second module

`backend/app/bayesian.py` implements a standard-library categorical Naive Bayes model with Laplace smoothing over 240 deterministic synthetic cases. Staff assessment output shows the posterior, evidence coverage, omitted facts, class likelihoods and an explicit synthetic-data warning. The unsaved what-if can vary monthly income and optionally EMI burden, credit-history category and bank cashflow. The generated target follows a documented fictional points rubric and is not real lender policy or observed repayment performance. Four focused Bayesian tests pass; TypeScript, Vite and portable HTML builds pass; Python source compilation passes. The full test discovery still needs the SQLAlchemy dependency used by database tests, so those tests did not run in this workspace.

## UCI benchmark results

Ran the categorical Naive Bayes benchmark on the [UCI Credit Approval dataset](https://archive.ics.uci.edu/dataset/27/credit+approval) by J. R. Quinlan ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The fixed-seed stratified split used 552 training records and 138 test records. On the test split, accuracy was 89.13%, positive-class precision was 91.07%, recall was 83.61%, and F1 was 87.18%. The confusion matrix contained 51 true positives, 5 false positives, 10 false negatives, and 72 true negatives.

The [results JSON](../backend/data/uci_credit_approval_metrics.json) records the split, preprocessing, and metrics. Three focused benchmark tests passed. These results describe one holdout on a historical dataset. The final CA-2 report PDF is pending.

## Supabase PostgreSQL connection option

Added a native Windows configuration for running FastAPI against Supabase PostgreSQL without Docker. Backend settings load `.env` and then `.env.supabase`, where cloud values take precedence while preserving local settings. SQLAlchemy/Psycopg uses TLS mode `require`. The optional Compose setups remain in the codebase, but are not needed for the user's selected run path. Readiness expects migration `0015_doc_policies`. The hosted connection has not yet been tested against the user's Supabase instance; local records are not automatically copied and uploaded files remain on the user's computer.

## CrediMate assistant

CrediMate is a rule-based assistant for the application process, document checklists, eligibility rules, Bayesian risk explanations and verification. It uses the existing public loan guidance and sends no free-text conversation to a service. Status lookup uses the applicant-only endpoint and displays the loan category and status for up to five applications. Staff can see case-specific assessment details in their authorized workspace. Frontend tests cover category-specific answers, authorized status display and sign-in required when access is denied.

CrediMate keeps a short chat transcript while the page is open and remembers the last loan category for follow-up questions. It also explains sign-in, password recovery, cancellation, staff roles, service status and the EMI calculator. The hosted app supports local OCR for JPG, PNG and WebP images up to 8 MB. It returns a likely document type, such as PAN or Aadhaar, and requests a clearer image when the heading is unknown or ambiguous. Images and recognized text stay in the browser. Document verification remains part of the authorized application workflow.
