import { FeatureIllustration } from "./FeatureIllustration";
import { GreetingAvatar } from "./GreetingAvatar";
import { useState } from "react";
import { ArrowLeft, Calculator, CheckCircle2, ClipboardList, ShieldCheck } from "lucide-react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";

import { ApplicantFeedback } from "./WorkspaceOperations";
import { DemoApplications } from "./DemoApplications";
import { LoanEmiEstimate } from "./LoanEmiEstimate";
const demoAllowed = window.location.protocol === "file:" ||
  ["localhost", "127.0.0.1"].includes(window.location.hostname);

export function PortalDemo({ account, onSignOut, signingOut = false, signOutError }: {
  account?: { full_name: string; email: string };
  onSignOut?: () => void;
  signingOut?: boolean;
  signOutError?: string;
}) {
  const { role: previewRole } = useParams();
  const role = account ? "applicant" : previewRole;
  const navigate = useNavigate();
  const [assigned, setAssigned] = useState(false);
  const [status, setStatus] = useState("submitted");
  const [showEmi, setShowEmi] = useState(false);
  if (!demoAllowed || (role !== "applicant" && role !== "staff")) return <Navigate to="/login" replace />;
  const applicant = role === "applicant";
  const shownStatus = status.replaceAll("_", " ").replace(/\b\w/g, value => value.toUpperCase());
  const money = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });

  return <div className="portal-shell">
    <header className="site-header"><div className="page-width header-inner">
      <Link className="header-home-link" to="/" aria-label="CrediVault home"><img className="brand-logo" src="./brand/credivault-horizontal.png" alt="CrediVault" /></Link>
      {account
        ? <button className="help-button" onClick={onSignOut} disabled={signingOut}>{signingOut ? "Signing out…" : "Sign out"}</button>
        : <button className="help-button" onClick={() => navigate("/login")}><ArrowLeft size={16} /> Back to sign-in</button>}
    </div></header>
    <main className="page-width workspace-main">
      {applicant && <span className="public-eyebrow">CrediVault Loan</span>}
      <div className="workspace-greeting">{account && <GreetingAvatar name={account.full_name} />}
        <h1>{account ? `Welcome, ${account.full_name}` : applicant ? "Applicant portal preview" : "Staff portal preview"}</h1>
      </div>
      {signOutError && <p className="workspace-error" role="alert">{signOutError}</p>}
      {!account && <p className="workspace-intro">Explore sample records and workflows.</p>}
      {applicant ? <>
        <section className="workspace-account-card"><FeatureIllustration symbol={ShieldCheck} tone="teal" />
          <div><h2>Applicant</h2><p>{account?.email ?? "applicant@example.com"}</p></div>
        </section>
        {account && <nav className="applicant-nav" aria-label="Applicant portal">
          <button type="button" aria-pressed={!showEmi} onClick={() => setShowEmi(false)}>My applications</button>
          <button type="button" aria-pressed={showEmi} onClick={() => setShowEmi(true)}><FeatureIllustration symbol={Calculator} workflowIcon={11} size="compact" /> EMI Calculator</button>
        </nav>}
        {account ? showEmi ? <div className="application-list-section"><LoanEmiEstimate /></div> : <><DemoApplications applicant /><ApplicantFeedback /></> : <section className="application-list-section">
          <div className="workspace-section-heading"><div><span className="public-eyebrow">Application tracking</span><h2>Your applications</h2><p>A sample application showing the information and status an applicant can review.</p></div></div>
          <article className="application-card">
            <div className="application-heading"><div><span className="public-eyebrow">Education loan</span><h3>{money.format(250000)} <span>· 36 months</span></h3></div><span className="application-status status-in_review">In review</span></div>
            <p className="application-purpose">Tuition and course expenses for the next academic year.</p>
            <div className="application-details"><span>Monthly income: <strong>{money.format(45000)}</strong></span><span>Work: <strong>Salaried</strong></span><span>Received: <strong>21/11/2026</strong></span></div>
            <div className="application-assignment"><span>Submitted by you</span><button className="history-toggle" type="button" onClick={event => {
              const target = event.currentTarget.nextElementSibling;
              if (target) target.toggleAttribute("hidden");
            }}>View sample history</button><span className="demo-history" hidden>Application submitted · Staff review started</span></div>
          </article>
        </section>}
      </> : <>
        <section className="workspace-account-card"><FeatureIllustration symbol={ShieldCheck} tone="teal" />
          <div><span className="public-eyebrow">Sample account</span><h2>Field Officer</h2><p>staff@example.com</p></div>
        </section>
        <section className="application-list-section">
          <div className="workspace-section-heading"><div><span className="public-eyebrow">Staff review</span><h2>Review queue</h2><p>Try the sample assignment and status controls. Updates reset when you leave the page.</p></div></div>
          <article className="application-card">
            <div className="application-heading"><div><span className="public-eyebrow">Business loan</span><h3>{money.format(800000)} <span>· 48 months</span></h3></div><span className={`application-status status-${status}`}>{shownStatus}</span></div>
            <p className="application-applicant">Sample applicant · applicant@example.com</p>
            <p className="application-purpose">Equipment purchase and working capital for a small business.</p>
            <div className="application-details"><span>Monthly income: <strong>{money.format(90000)}</strong></span><span>Work: <strong>Self-employed</strong></span><span>Received: <strong>20/11/2026</strong></span></div>
            <details className="application-review-checks" open>
              <summary><strong>Eligibility review checks</strong></summary>
              <dl>
                <dt>Application details · Provided</dt>
                <dd>The sample includes the loan amount, repayment term and business purpose.</dd>
                <dt>Income evidence · Needs review</dt>
                <dd>The applicant reports {money.format(90000)} per month. Check income records before assessing repayment capacity.</dd>
                <dt>Lender criteria · Awaiting policy</dt>
                <dd>No lender thresholds are configured for this preview. Eligibility remains undetermined.</dd>
              </dl>
            </details>
            <div className="application-assignment">
              <span>{assigned ? <span className="assignment-owned"><CheckCircle2 size={15} /> Assigned to you</span> : "Unassigned"}</span>
              {!assigned && <button type="button" onClick={() => setAssigned(true)}>Take review</button>}
            </div>
            {assigned && status !== "review_completed" && <div className="application-actions"><label htmlFor="demo-status">Update review status</label>
              <select id="demo-status" value={status} onChange={event => setStatus(event.target.value)}>
                {status === "submitted" && <option value="submitted">Submitted</option>}
                <option value="in_review">In review</option><option value="information_requested">More information requested</option>
                <option value="review_completed">Review completed</option>
              </select>
            </div>}
            <p className="demo-preview-disclaimer"><ClipboardList size={15} /> Preview actions reset when you leave this page.</p>
          </article>
        </section>
      </>}
    </main>
    <footer className="site-footer"><div className="page-width footer-inner"><span>© Smart Loan Eligibility Expert System</span><span>Smart Lending. Secure Decisions.</span></div></footer>
  </div>;
}
