import { useEffect, useState, type FormEvent } from "react";
import axios from "axios";
import { ArrowLeft, ArrowRight, Calculator, CheckCircle2, ClipboardList, Download, FilePlus2, FileText, LogOut, ShieldCheck, Sparkles, Upload } from "lucide-react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { FeatureIllustration } from "./FeatureIllustration";
import { GreetingAvatar } from "./GreetingAvatar";
import { ApplicationAssessment } from "./ApplicationAssessment";
import { DocumentRequirementSettings } from "./DocumentRequirementSettings";
import { ReviewPolicySettings } from "./ReviewPolicySettings";
import { StaffDirectory } from "./StaffDirectory";
import { FieldInspection } from "./FieldInspection";
import { SupportInbox } from "./AccountSupport";
import { DemoApplications } from "./DemoApplications";
import { ApplicationLocation } from "./ApplicationLocation";
import { LoanEmiEstimate } from "./LoanEmiEstimate";
import { ApplicantFeedback, ApplicationSummary as ApplicationMetrics, FeedbackInbox, StaffMembers, type ApplicationStage } from "./WorkspaceOperations";
import { PortalDemo } from "./PortalDemo";
import { purposeOptions, type DocumentRequirement } from "../content/loans";

type Identity = {
  account_kind: "applicant" | "staff";
  full_name: string;
  email: string;
  role_code: string;
  role_title: string;
  directory_only?: boolean;
  demo_applicant?: boolean;
  territory?: string | null;
};

type LoanApplication = {
  id: string;
  loan_category: string;
  requested_amount: number;
  tenure_months: number;
  purpose: string;
  monthly_income: number;
  employment_type: string;
  document_context: DocumentContext;
  status: "draft" | "submitted" | "in_review" | "information_requested" | "review_completed" | "approved" | "rejected" | "cancelled";
  rejection_reason?: string | null;
  created_at: string;
  updated_at: string;
  applicant_name?: string;
  applicant_email?: string;
  assigned_staff_name?: string | null;
  assigned_to_me?: boolean;
  can_take_review?: boolean;
  review_role: keyof typeof reviewAuthorities;
  physical_verification: keyof typeof inspectionLevels;
};
type ApplicationEvent = {
  event_type: "submitted" | "assigned" | "status_changed";
  actor_name: string;
  actor_role: string;
  from_status: LoanApplication["status"] | null;
  to_status: LoanApplication["status"] | null;
  note?: string | null;
  created_at: string;
};
type ApplicationDocument = {
  id: string;
  original_filename: string;
  content_type: string;
  drive_url?: string | null;
  document_type: string | null;
  version_number: number;
  supersedes_document_id: string | null;
  size_bytes: number;
  review_status: "pending" | "accepted" | "rejected";
  review_note: string | null;
  created_at: string;
  reviewed_at: string | null;
};
type DocumentReviewEvent = {
  id: string;
  document_id: string;
  reviewer_name: string;
  reviewer_role: string;
  from_status: "pending" | "accepted" | "rejected";
  to_status: "accepted" | "rejected";
  note: string | null;
  created_at: string;
};
type DocumentContext = {
  territory?: { state_name: string; district_name: string; subdistrict_name: string };
  purpose_type?: string;
  applicant_type?: string;
  age?: number;
  has_co_applicant?: boolean;
  has_guarantor?: boolean;
  secured?: boolean;
  collateral_available?: boolean;
  business_constitution?: string;
  agriculture_land_status?: string;
  patient_is_applicant?: boolean;
};

const categories = [
  ["personal", "Personal"], ["home", "Home"], ["education", "Education"],
  ["vehicle", "Vehicle"], ["business", "Business"], ["agriculture", "Agriculture"], ["medical", "Medical"],
];
const employmentTypes = [
  ["salaried", "Salaried"], ["self_employed", "Self-employed"], ["agriculture", "Agriculture"], ["other", "Other"],
];
const applicationSteps = ["Loan details", "Applicant details", "Review and save"] as const;
const historyFilters = ["All", "In progress", "Action needed", "Closed"] as const;
type HistoryFilter = typeof historyFilters[number];
type ApplicationField = HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement;
type ApplicationSummary = { amount: number; tenure: number; monthlyIncome: number; purpose: string };
const statusLabels: Record<LoanApplication["status"], string> = {
  draft: "Draft · proofs needed", submitted: "Submitted", in_review: "In review", information_requested: "More information requested", review_completed: "Review completed", approved: "Approved", rejected: "Rejected", cancelled: "Cancelled by applicant",
};
const nextStatuses: Partial<Record<LoanApplication["status"], LoanApplication["status"][]>> = {
  submitted: ["in_review", "information_requested"],
  in_review: ["information_requested", "review_completed"],
  information_requested: ["in_review", "review_completed"],
};
const inr = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });
const nice = (value: string) => value.replaceAll("_", " ").replace(/\b\w/g, letter => letter.toUpperCase());

function contextFromForm(values: FormData): DocumentContext {
  const text = (key: string) => String(values.get(key) ?? "").trim();
  const yesNo = (key: string) => text(key) ? text(key) === "yes" : undefined;
  const age = text("applicant_age");
  return {
    purpose_type: text("purpose_type") || undefined,
    applicant_type: text("applicant_type") || undefined,
    age: age ? Number(age) : undefined,
    has_co_applicant: yesNo("has_co_applicant"),
    has_guarantor: yesNo("has_guarantor"),
    secured: yesNo("secured"),
    collateral_available: yesNo("secured"),
    business_constitution: text("business_constitution") || undefined,
    agriculture_land_status: text("agriculture_land_status") || undefined,
    patient_is_applicant: text("patient_is_applicant") ? text("patient_is_applicant") === "yes" : undefined,
  };
}

function ApplicationDocuments({ application, staff, canReview, onMissingProofs }: { application: LoanApplication; staff: boolean; canReview: boolean; onMissingProofs?: (labels: string[]) => void }) {
  const [open, setOpen] = useState(application.status === "draft");
  const [documents, setDocuments] = useState<ApplicationDocument[]>([]);
  const [reviewHistory, setReviewHistory] = useState<DocumentReviewEvent[]>([]);
  const [requirements, setRequirements] = useState<DocumentRequirement[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");

  async function loadDocuments() {
    setLoading(true); setError("");
    try {
      const [documentsResponse, requirementsResponse, historyResponse] = await Promise.all([
        axios.get<ApplicationDocument[]>(`/api/v1/applications/${application.id}/documents`, { timeout: 12000 }),
        axios.get<{ requirements: DocumentRequirement[] }>(`/api/v1/applications/${application.id}/document-requirements`, { timeout: 12000 }),
        axios.get<DocumentReviewEvent[]>(`/api/v1/applications/${application.id}/document-review-history`, { timeout: 12000 }),
      ]);
      setDocuments(documentsResponse.data);
      setRequirements(requirementsResponse.data.requirements);
      setReviewHistory(historyResponse.data);
      const missing = requirementsResponse.data.requirements.filter(item => item.classification === "mandatory" &&
        !documentsResponse.data.some(document => document.document_type === item.id && document.review_status !== "rejected"));
      onMissingProofs?.(missing.map(item => item.label));
    } catch (cause) {
      const status = axios.isAxiosError(cause) ? cause.response?.status : null;
      setError(status ? `Documents could not be loaded (server error ${status}). Update the CrediVault files and restart the web container.` : "Documents could not be loaded. Check the server connection and try again.");
    }
    finally { setLoading(false); }
  }

  async function toggle() {
    const next = !open;
    setOpen(next);
    if (next) await loadDocuments();
  }

  useEffect(() => { if (application.status === "draft") void loadDocuments(); }, [application.id]);

  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (uploading) return;
    const form = event.currentTarget;
    const values = new FormData(form);
    const file = values.get("file");
    const documentType = values.get("document_type");
    if (typeof documentType !== "string" || !documentType) { setError("Choose the proof type first."); return; }
    if (!(file instanceof File) || !file.size) { setError("Choose a proof file to upload."); return; }
    const extension = file.name.toLowerCase().match(/\.(pdf|jpe?g|png)$/)?.[1];
    const contentType = extension === "pdf" ? "application/pdf" : extension === "png" ? "image/png" : extension === "jpg" || extension === "jpeg" ? "image/jpeg" : null;
    if (!contentType) { setError("Choose a PDF, JPG or PNG file."); return; }
    if (file.size > 10 * 1024 * 1024) { setError("Each proof must be 10 MB or smaller."); return; }
    setUploading(true); setError("");
    try {
      await axios.post(`/api/v1/applications/${application.id}/documents`, file, {
        headers: { "Content-Type": contentType, "X-Document-Type": documentType, "X-Document-Name": encodeURIComponent(file.name) },
        timeout: 60000,
      });
      await loadDocuments();
      form.reset();
    } catch (cause) {
      const status = axios.isAxiosError(cause) ? cause.response?.status : null;
      setError(status === 409 ? "This application is closed or has reached the 30-proof limit." :
        status === 413 ? "Each proof must be 10 MB or smaller." : status === 415 ? "Upload a valid PDF, JPG or PNG file." :
        status === 400 ? "Choose a valid proof type and filename." : "Could not upload the file. Check the connection and try again.");
    } finally { setUploading(false); }
  }

  async function review(documentId: string, status: "accepted" | "rejected") {
    setError("");
    try {
      const { data } = await axios.patch<ApplicationDocument>(`/api/v1/applications/${application.id}/documents/${documentId}`, { status, note: note.trim() || null }, { timeout: 12000 });
      setDocuments(previous => previous.map(item => item.id === documentId ? data : item));
      await loadDocuments();
      setNote("");
    } catch { setError("Document review could not be saved. Take the application for review and try again."); }
  }

  const statusLabel = (status: ApplicationDocument["review_status"]) => status === "accepted" ? "Accepted" : status === "rejected" ? "Replacement requested" : "Awaiting review";
  const matchedDocumentIds = new Set(requirements.flatMap(item => documents.filter(document => document.document_type === item.id).map(document => document.id)));
  const renderDocument = (document: ApplicationDocument) => {
    const latestVersion = Math.max(...documents.filter(item => item.document_type === document.document_type).map(item => item.version_number));
    const isLatest = document.version_number === latestVersion;
    const events = reviewHistory.filter(item => item.document_id === document.id);
    return <article className="document-row" key={document.id}>
    <div className="document-file-heading"><FileText size={24} aria-hidden="true" /><div><strong>{document.original_filename}</strong><span>Version {document.version_number} · {document.drive_url ? "Google Drive link" : `${(document.size_bytes / (1024 * 1024)).toFixed(2)} MB`} · {statusLabel(document.review_status)}{!isLatest ? " · Replaced" : ""}</span></div>
      {document.review_note && <small>Latest reviewer note: {document.review_note}</small>}
      {events.map(item => <small key={item.id}>{new Date(item.created_at).toLocaleString()} · {item.reviewer_name} ({item.reviewer_role}): {item.from_status} → {item.to_status}{item.note ? ` · ${item.note}` : ""}</small>)}
    </div>
    <a href={document.drive_url || `/api/v1/applications/${application.id}/documents/${document.id}/download?inline=true`} target="_blank" rel="noopener noreferrer">{document.drive_url ? "Open in Drive" : "Preview"}</a>
    {!document.drive_url && <a href={`/api/v1/applications/${application.id}/documents/${document.id}/download`}><Download size={15} /> Download</a>}
    {staff && canReview && isLatest && <div className="document-review-actions">
      <button type="button" onClick={() => void review(document.id, "accepted")}>Accept</button>
      <button type="button" onClick={() => void review(document.id, "rejected")}>Request replacement</button>
    </div>}
  </article>;
  };
  return <section className="application-documents">
    <button type="button" className="documents-toggle" onClick={() => void toggle()}><FileText size={16} />
      {open ? "Hide supporting documents" : "Supporting documents"} <span>{documents.length ? `(${documents.length})` : ""}</span>
    </button>
    {open && <div className="documents-panel">
      <p className="document-library-intro">{staff ? "Review each proof and its status here." : "Upload a PDF, JPG or PNG file under each requested proof. Files must be 10 MB or smaller. You can submit your application after every mandatory proof is uploaded."}</p>
      {loading && <span role="status">Loading documents…</span>}
      {error && <p className="documents-error" role="alert">{error}</p>}
      {!loading && documents.length === 0 && <p>No proofs added yet. Upload a file for each mandatory proof below.</p>}
      <div className="document-requirement-cards">{requirements.filter(item => item.classification !== "not_applicable").map(item => {
        const proofDocuments = documents.filter(document => document.document_type === item.id);
        return <article className={`document-requirement-card requirement-card-${item.classification}`} key={item.id}>
          <div className="document-requirement-heading"><strong>{item.label}</strong><span className={`requirement-badge requirement-${item.classification}`}>{nice(item.classification)}</span></div>
          <p>{item.reason}</p>
          {proofDocuments.map(renderDocument)}
          {!staff && !["review_completed", "approved", "rejected", "cancelled"].includes(application.status) && <form className="proof-upload-form" onSubmit={upload}>
            <input type="hidden" name="document_type" value={item.id} />
            <label>Proof file<input type="file" name="file" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png" required /></label>
            <button type="submit" disabled={uploading}><Upload size={15} /> {uploading ? "Uploading…" : proofDocuments.some(document => document.review_status === "rejected") ? "Upload replacement" : "Upload proof"}</button>
          </form>}
        </article>;
      })}</div>
      {documents.filter(document => !matchedDocumentIds.has(document.id)).map(renderDocument)}
      {staff && canReview && documents.length > 0 && <label className="document-note-field">Optional note for applicant
        <input value={note} onChange={event => setNote(event.target.value)} maxLength={500} placeholder="Explain what needs attention" />
      </label>}
      {!staff && application.status === "cancelled" && <p className="document-review-hint">This application was cancelled; uploads are closed.</p>}
      {staff && !canReview && <p className="document-review-hint">Take this application for review before accepting or requesting replacement documents.</p>}
    </div>}
  </section>;
}

const reviewAuthorities = {
  district_admin: "District Officer",
  state_admin: "State-level Officer",
  admin_department: "Administrative Department",
  main_admin: "Main Administrator",
};

const inspectionLevels = {
  none_required: "No mandatory physical verification",
  simple: "Simple physical verification",
  enhanced: "Enhanced physical inspection",
};

function ApplicationCard({ application, staff, onStatus, onSubmitDraft, onTake, onCancel, onHistory, historyOpen, historyLoading, events }: {
  application: LoanApplication;
  staff: boolean;
  onStatus: (id: string, status: LoanApplication["status"], reason?: string) => void;
  onSubmitDraft: (id: string) => void;
  onTake: (id: string) => void;
  onCancel: (id: string) => void;
  onHistory: (id: string) => void;
  historyOpen: boolean;
  historyLoading: boolean;
  events: ApplicationEvent[];
}) {
  const canReview = staff && (application.can_take_review || application.assigned_to_me) && application.status !== "cancelled";
  const location = application.document_context.territory;
  const [inspectOpen, setInspectOpen] = useState(false);
  const [missingProofs, setMissingProofs] = useState<string[] | null>(null);
  const [showReject, setShowReject] = useState(false);
  const [rejectionReason, setRejectionReason] = useState("");
  return <article className="application-card">
    <div className="application-heading">
      <div><span className="public-eyebrow">{nice(application.loan_category)} loan</span>
        <h3>{inr.format(application.requested_amount)} <span>· {application.tenure_months} months</span></h3></div>
      <span className={`application-status status-${application.status}`}>{statusLabels[application.status]}</span>
    </div>
    {staff && <p className="application-applicant">{application.applicant_name} · {application.applicant_email}</p>}
    {location && <p className="application-details">{location.subdistrict_name}, {location.district_name}, {location.state_name}</p>}
    <p className="application-purpose">{application.purpose}</p>
    {application.status === "rejected" && application.rejection_reason && <p className="application-rejection-reason"><strong>Reason for rejection</strong><br />{application.rejection_reason}</p>}
    <div className="application-details">
      <span>Monthly income: <strong>{inr.format(application.monthly_income)}</strong></span>
      <span>Work: <strong>{nice(application.employment_type)}</strong></span>
      <span>Received: <strong>{new Date(application.created_at).toLocaleDateString("en-IN")}</strong></span>
    </div>
    <div className="application-details">
      <span>Minimum approval authority: <strong>{reviewAuthorities[application.review_role]}</strong></span>
      <span>Inspection: <strong>{inspectionLevels[application.physical_verification]}</strong></span>
    </div>
    {staff && <details className="application-inspection" onToggle={event => setInspectOpen(event.currentTarget.open)}>
      <summary>Inspect application</summary>
      {inspectOpen && <FieldInspection applicationId={application.id} />}
    </details>}
    {(!staff || canReview) && <ApplicationDocuments application={application} staff={staff} canReview={Boolean(application.assigned_to_me) && application.status !== "approved"} onMissingProofs={setMissingProofs} />}
    {!staff && application.status === "draft" && <div className="application-actions"><p>{missingProofs === null ? "Checking mandatory proofs…" : missingProofs.length ? `Add these mandatory proofs: ${missingProofs.join(", ")}` : "Mandatory proofs are uploaded. You can submit your application."}</p><button className="primary-button" type="button" disabled={missingProofs === null || missingProofs.length > 0} onClick={() => onSubmitDraft(application.id)}>Submit application</button></div>}
    {canReview && <ApplicationAssessment applicationId={application.id} monthlyIncome={application.monthly_income} />}
    {staff && <div className="application-assignment">
      {canReview && application.assigned_to_me
        ? <span className="assignment-owned"><CheckCircle2 size={15} /> Assigned to you</span>
        : application.assigned_staff_name && <span>Assigned to {application.assigned_staff_name}</span>}
      {application.can_take_review && <button type="button" onClick={() => onTake(application.id)}>Take review</button>}
      <button className="history-toggle" type="button" onClick={() => onHistory(application.id)}>
        {historyOpen ? "Hide history" : "View history"}
      </button>
    </div>}
    {canReview && (nextStatuses[application.status]?.length ?? 0) > 0 && <div className="application-actions">
      <label htmlFor={`status-${application.id}`}>Update review status</label>
      <select id={`status-${application.id}`} value="" disabled={!application.assigned_to_me} onChange={event => {
        if (event.target.value) onStatus(application.id, event.target.value as LoanApplication["status"]);
      }}>
        <option value="">Choose status…</option>
        {nextStatuses[application.status]?.map(status => <option key={status} value={status}>{statusLabels[status]}</option>)}
      </select>
    </div>}
    {canReview && application.assigned_to_me && application.status === "review_completed" &&
      <div className="application-actions"><button className="primary-button" type="button" onClick={() => {
        if (window.confirm("Approve this loan application? The decision will be recorded in its history.")) onStatus(application.id, "approved");
      }}>Approve loan</button>
      <button className="secondary-button" type="button" onClick={() => setShowReject(value => !value)}>Reject application</button>
      {showReject && <form className="rejection-form" onSubmit={event => {
        event.preventDefault();
        if (window.confirm("Reject this application and show your reason to the applicant?")) onStatus(application.id, "rejected", rejectionReason.trim());
      }}><label>Reason for applicant<textarea required minLength={10} maxLength={500} value={rejectionReason} onChange={event => setRejectionReason(event.target.value)} /></label><button className="secondary-button" type="submit">Confirm rejection</button></form>}
      </div>}
    {!staff && <div className="application-assignment">
      <span>Submitted by you</span>
      {!["review_completed", "approved", "rejected", "cancelled"].includes(application.status) && <button className="cancel-application-button" type="button" onClick={() => onCancel(application.id)}>Cancel application</button>}
      <button className="history-toggle" type="button" onClick={() => onHistory(application.id)}>{historyOpen ? "Hide history" : "View history"}</button>
    </div>}
    {historyOpen && <div className="application-history" aria-live="polite">
      <strong>Application history</strong>
      {historyLoading ? <span>Loading history…</span> : events.map((item, index) => <div className="history-event" key={`${item.event_type}-${item.created_at}-${index}`}>
        <i aria-hidden="true" />
        <p><strong>{item.event_type === "submitted" ? "Application submitted" : item.event_type === "assigned" ? `Taken for review by ${item.actor_name}` : item.to_status === "cancelled" ? `Application cancelled by ${item.actor_name}` : `${statusLabels[item.from_status ?? "submitted"]} → ${statusLabels[item.to_status ?? "submitted"]}`}</strong>
          <span>{item.actor_name} · {item.actor_role} · {new Date(item.created_at).toLocaleString("en-IN")}</span>{item.note && <span>Reason: {item.note}</span>}</p>
      </div>)}
      {!historyLoading && events.length === 0 && <span>No history events are recorded.</span>}
    </div>}
  </article>;
}

export function Workspace({ onAskCrediMate }: { onAskCrediMate: () => void }) {
  const location = useLocation();
  const navigate = useNavigate();
  const [identity, setIdentity] = useState<Identity | null>(null);
  const [applications, setApplications] = useState<LoanApplication[]>([]);
  const [hasMoreApplications, setHasMoreApplications] = useState(false);
  const [adminPane, setAdminPane] = useState<"applications" | "users" | "expert" | "documents" | "territory" | "members" | "feedback" | "support">("applications");
  const [stage, setStage] = useState<ApplicationStage | null>(null);
  const [staffPane, setStaffPane] = useState<"applications" | "staff">("applications");
  const [applicantPane, setApplicantPane] = useState<"apply" | "history" | "feedback" | "emi">("apply");
  const [applicationStep, setApplicationStep] = useState(0);
  const [applicationSummary, setApplicationSummary] = useState<ApplicationSummary | null>(null);
  const [historyFilter, setHistoryFilter] = useState<HistoryFilter>("All");
  const [historyFor, setHistoryFor] = useState<string | null>(null);
  const [historyItems, setHistoryItems] = useState<ApplicationEvent[]>([]);
  const [historyBusy, setHistoryBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [newLoanCategory, setNewLoanCategory] = useState("");
  const [documentPreview, setDocumentPreview] = useState<DocumentRequirement[]>([]);
  const [documentPreviewError, setDocumentPreviewError] = useState("");

  useEffect(() => {
    if (location.state?.applicantPane === "history") setApplicantPane("history");
  }, [location.key, location.state]);
  const [previewBusy, setPreviewBusy] = useState(false);

  useEffect(() => {
    let active = true;
    async function loadWorkspace() {
      try {
        const { data } = await axios.get<Identity>("/api/v1/auth/me", { timeout: 12000 });
        if (data.directory_only || data.demo_applicant) {
          if (active) setIdentity(data);
          return;
        }
        const staff = data.account_kind === "staff";
        await axios.get(staff ? "/api/v1/workspaces/staff" : "/api/v1/workspaces/applicant", { timeout: 12000 });
        const { data: applicationsData } = await axios.get<LoanApplication[]>(
          staff ? "/api/v1/applications/queue" : "/api/v1/applications/mine", { timeout: 12000, params: staff && stage ? { stage } : undefined },
        );
        if (active) {
          setIdentity(data);
          setApplications(applicationsData);
          setHasMoreApplications(staff && applicationsData.length === 100);
          if (!staff && applicationsData.length) setApplicantPane("history");
        }
      } catch (cause) {
        const status = axios.isAxiosError(cause) ? cause.response?.status : null;
        if (status === 401) navigate("/login", { replace: true });
        else if (active) setError("Could not load your workspace. Check that the CrediVault server and database are running.");
      } finally { if (active) setLoading(false); }
    }
    void loadWorkspace();
    return () => { active = false; };
  }, [navigate, stage]);

  async function signOut() {
    if (busy) return;
    setBusy(true);
    try { await axios.post("/api/v1/auth/logout", {}, { timeout: 12000 }); navigate("/login", { replace: true }); }
    catch { setError("Could not end this session. Check the server connection and try again."); }
    finally { setBusy(false); }
  }

  async function submitApplication(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || previewBusy) return;
    const form = event.currentTarget;
    const invalid = [...form.querySelectorAll<ApplicationField>("input:invalid, select:invalid, textarea:invalid")]
      .find(field => applicationStep === 2 || Number(field.closest("[data-application-step]")?.getAttribute("data-application-step")) === applicationStep);
    if (invalid) {
      const invalidStep = Number(invalid.closest("[data-application-step]")?.getAttribute("data-application-step"));
      if (invalidStep === applicationStep) invalid.reportValidity();
      else {
        setApplicationStep(invalidStep);
        requestAnimationFrame(() => invalid.reportValidity());
      }
      return;
    }
    const values = new FormData(form);
    if (applicationStep < 2) {
      if (applicationStep === 1) {
        setApplicationSummary({
          amount: Number(values.get("requested_amount")),
          tenure: Number(values.get("tenure_months")),
          monthlyIncome: Number(values.get("monthly_income")),
          purpose: String(values.get("purpose") ?? ""),
        });
      }
      goToApplicationStep(applicationStep + 1);
      return;
    }
    setBusy(true); setError(""); setNotice("");
    try {
      const { data } = await axios.post<LoanApplication>("/api/v1/applications", {
        loan_category: values.get("loan_category"), requested_amount: Number(values.get("requested_amount")),
        tenure_months: Number(values.get("tenure_months")), purpose: values.get("purpose"),
        monthly_income: Number(values.get("monthly_income")), employment_type: values.get("employment_type"),
        document_context: contextFromForm(values),
        subdistrict_code: Number(values.get("subdistrict_code")),
        consent: values.get("consent") === "on",
      }, { timeout: 12000 });
      setApplications(previous => [data, ...previous]);
      form.reset(); setNewLoanCategory(""); setDocumentPreview([]); setDocumentPreviewError("");
      setApplicationStep(0); setApplicationSummary(null); setHistoryFilter("All"); setApplicantPane("history");
      setNotice("Draft saved. Upload the mandatory proofs in Application history, then select Submit application.");
      requestAnimationFrame(() => document.getElementById("application-history-heading")?.focus());
    } catch (cause) {
      const status = axios.isAxiosError(cause) ? cause.response?.status : null;
      setError(status === 401 ? "Your session expired. Sign in again to continue." : "Application could not be submitted. Check the details and try again.");
    } finally { setBusy(false); }
  }

  function goToApplicationStep(step: number) {
    setApplicationStep(step);
    requestAnimationFrame(() => document.getElementById(`loan-step-${step}-heading`)?.focus());
  }

  async function previewApplicationDocuments(button: HTMLButtonElement) {
    const form = button.form;
    if (!form || previewBusy) return;
    const values = new FormData(form);
    const category = String(values.get("loan_category") ?? "");
    const employment = String(values.get("employment_type") ?? "");
    const purposeType = String(values.get("purpose_type") ?? "");
    const applicantType = String(values.get("applicant_type") ?? "");
    if (!category || !employment || !purposeType || !applicantType) {
      setDocumentPreviewError("Choose the loan category, specific purpose, applicant type and income source first.");
      return;
    }
    if (category === "business" && !values.get("business_constitution")) { setDocumentPreviewError("Choose the business constitution first."); return; }
    if (category === "agriculture" && !values.get("agriculture_land_status")) { setDocumentPreviewError("Choose the land or cultivation status first."); return; }
    setPreviewBusy(true); setDocumentPreviewError("");
    try {
      const { data } = await axios.post<{ requirements: DocumentRequirement[] }>("/api/v1/document-requirements/preview", {
        loan_category: category, employment_type: employment, context: contextFromForm(values),
      }, { timeout: 12000 });
      setDocumentPreview(data.requirements);
    } catch {
      setDocumentPreviewError("Could not generate the document checklist. Check the server connection and try again.");
    } finally { setPreviewBusy(false); }
  }

  async function loadMoreApplications() {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const { data } = await axios.get<LoanApplication[]>("/api/v1/applications/queue", {
        params: { offset: applications.length, stage: stage ?? undefined }, timeout: 12000,
      });
      setHasMoreApplications(data.length === 100);
      setApplications(previous => [...previous, ...data]);
    } catch { setError("Could not load more applications. Try again."); }
    finally { setBusy(false); }
  }

  async function changeStatus(id: string, status: LoanApplication["status"], reason?: string) {
    if (busy) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const { data } = await axios.patch<LoanApplication>(`/api/v1/applications/${id}/status`, { status, reason }, { timeout: 12000 });
      setApplications(previous => previous.map(item => item.id === id ? data : item));
      setNotice(`Review status updated to “${statusLabels[data.status]}”.`);
    } catch (cause) {
      const detail = axios.isAxiosError(cause) && cause.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Status could not be updated. Refresh the queue and try again.");
    }
    finally { setBusy(false); }
  }

  async function submitDraft(id: string) {
    if (busy) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const { data } = await axios.post<LoanApplication>(`/api/v1/applications/${id}/submit`, {});
      setApplications(previous => previous.map(item => item.id === id ? data : item));
      setNotice("Application submitted for review.");
    } catch (cause) {
      const detail = axios.isAxiosError(cause) && cause.response?.data?.detail;
      setError(typeof detail === "string" ? detail : "Could not submit the application. Try again.");
    } finally { setBusy(false); }
  }

  async function cancelApplication(id: string) {
    if (busy || !window.confirm("Cancel this application? You will not be able to upload more documents.")) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const { data } = await axios.post<LoanApplication>(`/api/v1/applications/${id}/cancel`, {}, { timeout: 12000 });
      setApplications(previous => previous.map(item => item.id === id ? data : item));
      setNotice("Application cancelled. The change is recorded in its history.");
    } catch (cause) {
      const status = axios.isAxiosError(cause) ? cause.response?.status : null;
      setError(status === 409 ? "This application has already completed review or was already cancelled." : "Application could not be cancelled. Refresh and try again.");
    } finally { setBusy(false); }
  }

  async function takeReview(id: string) {
    if (busy) return;
    setBusy(true); setError(""); setNotice("");
    try {
      const { data } = await axios.post<LoanApplication>(`/api/v1/applications/${id}/assign-to-me`, {}, { timeout: 12000 });
      setApplications(previous => previous.map(item => item.id === id ? data : item));
      setNotice("Application assigned to you. Review status changes are now enabled.");
    } catch (cause) {
      const status = axios.isAxiosError(cause) ? cause.response?.status : null;
      setError(status === 409 ? "Another staff member has already taken this application." : "Could not assign this application. Refresh the queue and try again.");
    } finally { setBusy(false); }
  }

  async function toggleHistory(id: string) {
    if (historyFor === id) { setHistoryFor(null); return; }
    setHistoryFor(id); setHistoryItems([]); setHistoryBusy(true);
    try {
      const { data } = await axios.get<ApplicationEvent[]>(`/api/v1/applications/${id}/events`, { timeout: 12000 });
      setHistoryItems(data);
    } catch { setError("Could not load the application history."); }
    finally { setHistoryBusy(false); }
  }

  const staff = identity?.account_kind === "staff";
  const actionNeeded = applications.filter(application => application.status === "information_requested");
  const inProgress = applications.filter(application => ["draft", "submitted", "in_review"].includes(application.status));
  const closed = applications.filter(application => ["review_completed", "approved", "rejected", "cancelled"].includes(application.status));
  const historyGroups = { All: applications, "In progress": inProgress, "Action needed": actionNeeded, Closed: closed };
  const visibleApplications = staff ? applications : historyGroups[historyFilter];
  if (identity?.demo_applicant) return <PortalDemo account={identity} onSignOut={signOut} signingOut={busy} signOutError={error} />;
  return <div className="portal-shell">
    <header className="site-header"><div className="page-width header-inner">
      <Link className="header-home-link" to="/" aria-label="CrediVault home"><img className="brand-logo" src="./brand/credivault-horizontal.png" alt="CrediVault" /></Link>
      <button className="help-button" onClick={signOut} disabled={busy}><LogOut size={16} /> {busy ? "Working…" : "Sign out"}</button>
    </div></header>
    <main className="page-width workspace-main">
      {identity && <>
        <section className="workspace-overview" aria-labelledby="workspace-title">
          <div>
            <span className="public-eyebrow"><ShieldCheck size={16} /> {identity.role_code === "main_admin" ? "Admin Control Center" : staff ? "Staff workspace" : "CrediVault Loan"}</span>
            <div className="workspace-greeting"><GreetingAvatar name={identity.full_name} /><h1 id="workspace-title">Welcome, {identity.full_name}</h1></div>
            <p className="workspace-intro">{identity.directory_only ? "Browse officers and applications in your area." : staff ? "Review applications, documents, and CrediMate reports." : "Start an application, upload documents, and follow your progress."}</p>
          </div>
          <div className="workspace-account-card">
            <FeatureIllustration symbol={ShieldCheck} workflowIcon={6} tone="teal" />
            <div><h2>{identity.role_title}</h2><p>{identity.email}</p>
              {identity.territory && <p>{identity.territory}</p>}
            </div>
          </div>
        </section>
        {!staff && <nav className="applicant-nav" aria-label="Applicant portal">
          <button type="button" aria-controls="applicant-apply" aria-pressed={applicantPane === "apply"} onClick={() => setApplicantPane("apply")}><FeatureIllustration symbol={FilePlus2} workflowIcon={0} size="compact" /> Apply for a loan</button>
          <button type="button" aria-controls="applicant-history" aria-pressed={applicantPane === "history"} onClick={() => setApplicantPane("history")}><FeatureIllustration symbol={ClipboardList} workflowIcon={8} size="compact" /> Application history</button>
          <button type="button" aria-pressed={applicantPane === "feedback"} onClick={() => setApplicantPane("feedback")}><FeatureIllustration symbol={FileText} workflowIcon={1} size="compact" /> Feedback</button>
          <button type="button" aria-pressed={applicantPane === "emi"} onClick={() => setApplicantPane("emi")}><FeatureIllustration symbol={Calculator} workflowIcon={11} size="compact" /> EMI Calculator</button>
          <button type="button" aria-haspopup="dialog" onClick={onAskCrediMate}><FeatureIllustration symbol={Sparkles} workflowIcon={10} size="compact" /> Ask CrediMate</button>
        </nav>}
        {error && <p className="workspace-feedback is-error" role="alert">{error}</p>}
        {notice && <p className="workspace-feedback is-success" role="status"><CheckCircle2 size={17} /> {notice}</p>}
        {identity.role_code === "main_admin" && <nav className="applicant-nav" aria-label="Admin Control Center">
          <button type="button" aria-pressed={adminPane === "applications"} onClick={() => { setStage(null); setAdminPane("applications"); }}><FeatureIllustration symbol={ClipboardList} workflowIcon={8} size="compact" /> Loan Applications</button>
          {!identity.directory_only && <button type="button" aria-pressed={adminPane === "territory"} onClick={() => setAdminPane("territory")}><FeatureIllustration symbol={ClipboardList} homeIcon={3} size="compact" tone="teal" /> Territory Applications</button>}
          <button type="button" aria-pressed={adminPane === "users"} onClick={() => setAdminPane("users")}><FeatureIllustration symbol={ShieldCheck} workflowIcon={5} size="compact" tone="teal" /> Manage Staff</button>
          <button type="button" aria-pressed={adminPane === "members"} onClick={() => setAdminPane("members")}><FeatureIllustration symbol={ShieldCheck} workflowIcon={4} size="compact" /> Members</button>
          <button type="button" aria-pressed={adminPane === "feedback"} onClick={() => setAdminPane("feedback")}><FeatureIllustration symbol={FileText} workflowIcon={10} size="compact" tone="violet" /> Feedback</button>
          {!identity.directory_only && <>
            <button type="button" aria-pressed={adminPane === "support"} onClick={() => setAdminPane("support")}><FeatureIllustration symbol={FileText} workflowIcon={3} size="compact" tone="amber" /> Account Support</button>
            <button type="button" aria-pressed={adminPane === "expert"} onClick={() => setAdminPane("expert")}><FeatureIllustration symbol={Sparkles} homeIcon={5} size="compact" tone="teal" /> AI Expert System</button>
            <button type="button" aria-pressed={adminPane === "documents"} onClick={() => setAdminPane("documents")}><FeatureIllustration symbol={FileText} workflowIcon={1} size="compact" /> Document Policies</button>
          </>}
        </nav>}
        {identity.territory && identity.role_code !== "main_admin" && <nav className="applicant-nav" aria-label="Staff workspace">
          <button type="button" aria-pressed={staffPane === "applications"} onClick={() => { setStage(null); setStaffPane("applications"); }}><FeatureIllustration symbol={ClipboardList} workflowIcon={8} size="compact" /> Loan Applications</button>
          <button type="button" aria-pressed={staffPane === "staff"} onClick={() => setStaffPane("staff")}><FeatureIllustration symbol={ShieldCheck} workflowIcon={5} size="compact" tone="teal" /> Manage Staff</button>
        </nav>}
        {((identity.role_code === "main_admin" && (adminPane === "applications" || adminPane === "territory")) ||
          (staffPane === "applications" && (identity.territory ||
          (identity.directory_only && ["state_admin", "district_admin", "field_officer"].includes(identity.role_code))))) &&
          <ApplicationMetrics active={adminPane === "applications" && staffPane === "applications" ? stage : null} onSelect={next => {
            if (busy) return;
            setStage(next);
            setAdminPane("applications");
            setStaffPane("applications");
            setHistoryFor(null);
            requestAnimationFrame(() => document.getElementById("staff-application-results")?.scrollIntoView({ block: "start" }));
          }} />}
        <div id="staff-application-results" />
        {identity.role_code === "main_admin" && adminPane === "members" && <StaffMembers />}
        {identity.role_code === "main_admin" && adminPane === "feedback" && <FeedbackInbox />}
        {identity.territory && staffPane === "staff" && <StaffDirectory mainAdministrator={false} demoOnly={false} />}
        {((identity.directory_only && identity.role_code !== "main_admin") || (identity.role_code === "main_admin" && adminPane === "users"))
          && <StaffDirectory mainAdministrator={identity.role_code === "main_admin"} demoOnly={Boolean(identity.directory_only)} />}
        {identity.role_code === "main_admin" && !identity.directory_only && adminPane === "expert" && <section>
          <p className="workspace-intro">The expert system analyzes eligibility and explains its recommendations. Authorized human officers make lending decisions.</p>
          <ReviewPolicySettings />
        </section>}
        {identity.role_code === "main_admin" && !identity.directory_only && adminPane === "documents" && <DocumentRequirementSettings />}
        {identity.role_code === "main_admin" && !identity.directory_only && adminPane === "support" && <SupportInbox />}
        {!staff && applicantPane === "feedback" && <ApplicantFeedback />}
        {!staff && applicantPane === "emi" && <div className="application-list-section"><LoanEmiEstimate /></div>}
        {!staff && <section className="application-form-section workspace-form-panel" id="applicant-apply" hidden={applicantPane !== "apply"}>
          <div className="workspace-section-heading"><div><span className="public-eyebrow">Demo only</span><h2>Apply for a loan</h2><p>Save your details as a draft. Upload every mandatory proof in Application history before submitting it for review.</p></div></div>
          <form className="application-form guided-loan-form" noValidate onSubmit={submitApplication} onChange={event => {
            if ((event.target as HTMLElement).closest("[data-application-step='0'], [data-application-step='1']")) {
              setDocumentPreview([]);
              setDocumentPreviewError("");
            }
          }}>
            <ol className="loan-stepper" aria-label="Application steps">
              {applicationSteps.map((title, index) => <li key={title} aria-current={index === applicationStep ? "step" : undefined} className={index < applicationStep ? "is-complete" : undefined}>
                <span>{index < applicationStep ? <CheckCircle2 size={19} aria-label="Completed" /> : index + 1}</span>{title}
              </li>)}
            </ol>
            <div className="application-form-step" data-application-step="0" hidden={applicationStep !== 0}>
              <h3 id="loan-step-0-heading" tabIndex={-1}>What are you applying for?</h3>
              <label>Loan category<select name="loan_category" required value={newLoanCategory} onChange={event => { setNewLoanCategory(event.target.value); setDocumentPreview([]); setDocumentPreviewError(""); }}><option value="" disabled>Select a category</option>{categories.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
              <label>Specific loan purpose<select key={newLoanCategory} name="purpose_type" required disabled={!newLoanCategory} defaultValue=""><option value="" disabled>{newLoanCategory ? "Select the purpose" : "Select a loan category first"}</option>{(purposeOptions[newLoanCategory] ?? []).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
              <label>Amount requested (₹)<input name="requested_amount" type="number" min="1000" max="100000000" step="1000" required placeholder="e.g. 250000" /></label>
              <label>Repayment period (months)<input name="tenure_months" type="number" min="1" max="360" required placeholder="e.g. 36" /></label>
              <label className="application-purpose-field">Purpose of the loan<textarea name="purpose" minLength={10} maxLength={500} rows={3} required placeholder="Briefly describe what the loan will be used for." /></label>
            </div>
            <div className="application-form-step" data-application-step="1" hidden={applicationStep !== 1}>
              <h3 id="loan-step-1-heading" tabIndex={-1}>Tell us about the applicant</h3>
              <ApplicationLocation key={applications[0]?.id ?? "new-application"} />
              {newLoanCategory && <label>Applicant type<select name="applicant_type" required defaultValue=""><option value="" disabled>Select applicant type</option>{[["salaried", "Salaried employee"], ["self_employed", "Self-employed"], ["professional", "Professional"], ["pensioner", "Pensioner"], ["student", "Student"], ["farmer", "Farmer"], ["other", "Other"]].map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>}
              {newLoanCategory && <label>Applicant age (optional)<input name="applicant_age" type="number" min="0" max="120" placeholder="Age in years" /></label>}
              <label>Monthly income (₹)<input name="monthly_income" type="number" min="0" max="100000000" step="1000" required placeholder="e.g. 45000" /></label>
              <label>Work or income source<select name="employment_type" required defaultValue=""><option value="" disabled>Select one</option>{employmentTypes.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
              {newLoanCategory && <label>Co-applicant included?<select name="has_co_applicant" defaultValue="no"><option value="no">No</option><option value="yes">Yes</option></select></label>}
              {newLoanCategory && <label>Guarantor included?<select name="has_guarantor" defaultValue="no"><option value="no">No</option><option value="yes">Yes</option></select></label>}
              {newLoanCategory && <label>Will you offer property or other collateral?<select name="secured" defaultValue="no"><option value="no">No</option><option value="yes">Yes</option></select></label>}
              {newLoanCategory === "business" && <label>Business constitution<select name="business_constitution" required defaultValue=""><option value="" disabled>Select constitution</option>{[["sole_proprietorship", "Sole proprietorship"], ["partnership", "Partnership"], ["llp", "LLP"], ["private_company", "Private limited company"], ["public_company", "Public limited company"], ["trust_society", "Trust or society"]].map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>}
              {newLoanCategory === "agriculture" && <label>Land or cultivation status<select name="agriculture_land_status" required defaultValue=""><option value="" disabled>Select status</option>{[["owner", "Owner-cultivator"], ["tenant", "Tenant farmer"], ["sharecropper", "Sharecropper"], ["group", "Farmer group / FPO / SHG / JLG"], ["not_applicable", "No land or cultivation record applies"]].map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>}
              {newLoanCategory === "medical" && <label>Is the applicant the patient?<select name="patient_is_applicant" defaultValue="yes"><option value="yes">Yes</option><option value="no">No</option></select></label>}
            </div>
            <div className="application-form-step" data-application-step="2" hidden={applicationStep !== 2}>
              <h3 id="loan-step-2-heading" tabIndex={-1}>Review your request</h3>
              {applicationSummary && <div className="loan-review-summary">
                <dl>
                  <div><dt>Loan category</dt><dd>{nice(newLoanCategory)}</dd></div>
                  <div><dt>Amount requested</dt><dd>{inr.format(applicationSummary.amount)}</dd></div>
                  <div><dt>Repayment term</dt><dd>{applicationSummary.tenure} months</dd></div>
                  <div><dt>Reported monthly income</dt><dd>{inr.format(applicationSummary.monthlyIncome)}</dd></div>
                </dl>
                <p>{applicationSummary.purpose}</p>
              </div>}
              {newLoanCategory && <div className="application-purpose-field new-application-docs">
                <button type="button" className="secondary-button" onClick={event => void previewApplicationDocuments(event.currentTarget)} disabled={previewBusy}>{previewBusy ? "Generating checklist…" : "Show my document checklist"}</button>
                <p>Checklist items change with the selected purpose and applicant details. These are example requirements; lender or scheme policy may vary.</p>
                {documentPreviewError && <p className="documents-error" role="alert">{documentPreviewError}</p>}
                {documentPreview.length > 0 && <ul className="document-requirements">{documentPreview.filter(item => item.classification !== "not_applicable").map(item => <li key={item.id}>
                  <strong>{item.label}</strong> <span className={`requirement-badge requirement-${item.classification}`}>{nice(item.classification)}</span>
                  <small>{item.reason}</small>
                </li>)}</ul>}
              </div>}
              <label className="application-consent"><input type="checkbox" name="consent" required />I agree to share these details with authorized CrediVault staff for application review.</label>
            </div>
            <div className="loan-step-actions">
              {applicationStep > 0 && <button className="secondary-button" type="button" disabled={busy || previewBusy} onClick={() => goToApplicationStep(applicationStep - 1)}><ArrowLeft size={17} /> Back</button>}
              <button className="primary-button" type="submit" disabled={busy || previewBusy}>{busy ? "Saving…" : applicationStep === 2 ? "Save draft and upload proofs" : "Continue"} <ArrowRight size={17} /></button>
            </div>
          </form>
        </section>}
        {!identity.directory_only && <section className="application-list-section" id="applicant-history" hidden={(!staff && applicantPane !== "history") || (identity.role_code === "main_admin" && adminPane !== "applications") || (Boolean(identity.territory) && staffPane !== "applications")}>
          <div className="workspace-section-heading"><div><h2 id="application-history-heading" tabIndex={-1}>{identity.role_code === "main_admin" ? "Loan applications" : identity.territory ? "Submitted applications in your territory" : staff ? "Review queue" : "Application history"}</h2><p>{identity.role_code === "main_admin" ? "Monitor applications across all review tiers. The Administrative Department can approve up to ₹2 lakh, district officers up to ₹10 lakh, state officers up to ₹50 lakh, and the Main Administrator any amount." : staff ? "CrediMate provides recommendations. An authorized officer reviews each application." : "Open an application to see its status, upload documents, and review its timeline."}</p></div></div>
          {!staff && applications.length > 0 && <div className="loan-history-filters" aria-label="Filter application history" role="group">
            {historyFilters.map(filter => <button type="button" key={filter} aria-pressed={historyFilter === filter} onClick={() => setHistoryFilter(filter)}>{filter}<span>{historyGroups[filter].length}</span></button>)}
          </div>}
          {visibleApplications.length ? <div className="application-list">{visibleApplications.map(application => <ApplicationCard key={application.id}
            application={application} staff={Boolean(staff)} onStatus={changeStatus} onSubmitDraft={submitDraft} onTake={takeReview} onCancel={cancelApplication} onHistory={toggleHistory}
            historyOpen={historyFor === application.id} historyLoading={historyFor === application.id && historyBusy}
            events={historyFor === application.id ? historyItems : []} />)}</div>
            : <div className="application-empty"><ClipboardList size={22} /><p>{staff ? "There are no applications in the queue yet." : applications.length ? "No applications match this filter." : "You have not submitted an application yet."}</p>
              {!staff && !applications.length && <button type="button" className="secondary-button" onClick={() => setApplicantPane("apply")}>Start an application <ArrowRight size={16} /></button>}</div>}
          {staff && hasMoreApplications && <button type="button" className="secondary-button" disabled={busy} onClick={loadMoreApplications}>Load more applications</button>}
        </section>}
        {identity.territory && staffPane === "applications" && stage !== "approved" && <DemoApplications key={stage} admin stage={stage ?? undefined} title="Sample applications in your territory" />}
        {((identity.directory_only && ["district_admin", "state_admin", "field_officer"].includes(identity.role_code))
            || (identity.role_code === "main_admin" && (identity.directory_only ? adminPane === "applications" : adminPane === "territory" || (adminPane === "applications" && stage !== null)))) && stage !== "approved"
          && <DemoApplications key={stage} admin stage={stage ?? undefined} title={identity.directory_only ? undefined : "Sample applications"} />}
      </>}
      {!identity && (loading ? <p className="workspace-loading" role="status">Checking your sign-in…</p> : error && <p className="workspace-error" role="alert">{error}</p>)}
    </main>
    <footer className="site-footer"><div className="page-width footer-inner"><span>© Smart Loan Eligibility Expert System</span><span>Authorized staff record review progress. Lending decisions are human-led.</span></div></footer>
  </div>;
}
