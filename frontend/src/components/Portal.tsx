import { useEffect, useRef, useState, type FormEvent } from "react";
import axios from "axios";
import { Link, useNavigate } from "react-router-dom";
import {
  Activity, BriefcaseBusiness, CircleHelp, ClipboardList, FileCheck2, Info, KeyRound,
  Landmark, LockKeyhole, Mail, Play, ShieldCheck, UserRound, UsersRound,
} from "lucide-react";
import { journey, type PortalKind } from "../content/guide";
import { Modal } from "./Modal";
import { SystemStatus } from "./SystemStatus";
import { FeatureIllustration } from "./FeatureIllustration";

import { AccountSupport } from "./AccountSupport";
import { Registration } from "./Registration";

type Panel = "reset" | "contact" | "registration" | "help" | "status" | null;
const journeyIcons = [ClipboardList, FileCheck2, UsersRound];

function JourneyCard() {
  return (
    <aside className="journey-card" aria-labelledby="journey-title">
      <div className="dossier-art" aria-hidden="true">
        <div className="draft-grid" /><div className="orbit first" /><div className="orbit second" />
        <div className="file-back" />
        <div className="file-sheet">
          <div className="file-top"><span className="bank-stamp"><Landmark size={23} /></span><span>Loan application</span></div>
          <div className="paper-lines"><i /><i /><i /></div><div className="paper-signature" />
        </div>
        <div className="portal-journey-emblem"><FeatureIllustration symbol={ShieldCheck} workflowIcon={6} tone="teal" size="feature" /></div>
      </div>
      <div className="journey-body">
        <h2 id="journey-title">The application journey</h2>
        <p>From your first submission to a decision by an authorized reviewer.</p>
        <ol className="journey-list">{journey.map((step, index) => {
          const Icon = journeyIcons[index];
          return <li key={step.title}><FeatureIllustration symbol={Icon} workflowIcon={index} size="compact" tone="teal" />{step.title}</li>;
        })}</ol>
      </div>
    </aside>
  );
}

export function Portal({ onReplay }: { onReplay: () => void }) {
  const [kind, setKind] = useState<PortalKind>("applicant");
  const [panel, setPanel] = useState<Panel>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const navigate = useNavigate();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => { heading.current?.focus({ preventScroll: true }); }, []);
  const applicant = kind === "applicant";
  const preview = window.location.protocol === "file:" ||
    document.querySelector('meta[name="credivault-portable"]') !== null;

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (preview || busy) return;
    const values = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      const result = await axios.post("/api/v1/auth/login", {
        email: values.get("email"), password: values.get("password"), workspace: kind,
      }, { timeout: 12000 });
      if (result.status !== 200 || !result.data?.account_kind) throw new Error("Unexpected sign-in response");
      navigate("/workspace", { replace: true });
    } catch (cause) {
      const status = axios.isAxiosError(cause) ? cause.response?.status : null;
      if (status === 401) setError("Email, password or selected workspace is incorrect.");
      else if (status === 429) setError("Sign-in is busy. Try again shortly.");
      else setError("Could not sign in. Check that CrediVault and its database are running.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="portal-shell">
      <header className="site-header">
        <div className="page-width header-inner">
          <Link className="header-home-link" to="/" aria-label="CrediVault home"><img className="brand-logo" src="./brand/credivault-horizontal.png" alt="CrediVault" /></Link>
          <nav aria-label="Portal tools">
            <button className="header-tool" aria-label="Replay intro" onClick={onReplay}>
              <Play size={16} /><span>Replay<span className="header-detail"> intro</span></span>
            </button>
            <button className="help-button" onClick={() => setPanel("help")}><CircleHelp size={17} /> Help</button>
          </nav>
        </div>
      </header>
      <main className="page-width access-layout">
        <JourneyCard />
        <section className="access-panel" aria-labelledby="access-heading">
          <FeatureIllustration symbol={KeyRound} workflowIcon={3} />
          <h1 id="access-heading" tabIndex={-1} ref={heading}>Portal sign-in</h1>
          <p className="access-intro">{applicant ? "Sign in to CrediVault Loan to submit or track a loan application." : "Sign in to your CrediVault staff workspace to review applications."}</p>
          <fieldset className="portal-switch"><legend className="sr-only">Workspace</legend>
            <label><input type="radio" name="workspace" value="applicant" checked={applicant} onChange={() => { setKind("applicant"); setError(""); }} />
              <span><FeatureIllustration symbol={UserRound} workflowIcon={4} size="compact" /> Applicant</span></label>
            <label><input type="radio" name="workspace" value="staff" checked={!applicant} onChange={() => { setKind("staff"); setError(""); }} />
              <span><FeatureIllustration symbol={BriefcaseBusiness} workflowIcon={5} size="compact" tone="teal" /> Staff</span></label>
          </fieldset>
          <form className="login-form" onSubmit={signIn}>
            <fieldset className="credentials" disabled={busy || preview} aria-describedby={preview ? "preview-notice" : undefined}>
              <legend className="sr-only">{applicant ? "Applicant" : "Staff"} sign in</legend>
              <label htmlFor="email">Email address</label>
              <div className="field-wrap"><Mail size={18} /><input id="email" name="email" type="email" required autoComplete="username" placeholder={applicant ? "Registered email address" : "Staff email address"} /></div>
              <label htmlFor="password">Password</label>
              <div className="field-wrap"><LockKeyhole size={18} /><input id="password" name="password" type="password" required autoComplete="current-password" placeholder="Account password" /></div>
            </fieldset>
            <p className="login-error" role="alert" aria-live="polite">{error}</p>
            <button className="primary-button" type="submit" disabled={busy || preview}>{busy ? "Signing in…" : "Sign in"}</button>
          </form>
          {preview && <div id="preview-notice" className="preview-note"><Info size={17} /><span><strong>Offline preview.</strong> Sign in is available when the full-stack CrediVault site is running.</span></div>}
          <div className="portal-action-slot">
            <button className="forgot-password-link" disabled={preview} onClick={() => setPanel("reset")}>Forgot your password?</button>
            <button className="forgot-password-link" disabled={preview} onClick={() => setPanel("contact")}>Contact an administrator</button>
          </div>
          <div className="signup-link">
            {applicant ? <>New to CrediVault? <button onClick={() => setPanel("registration")}>Sign up</button></>
              : <span>Staff accounts are created by an administrator.</span>}
          </div>
        </section>
      </main>
      <footer className="site-footer"><div className="page-width footer-inner">
        <span>© Smart Loan Eligibility Expert System</span>
        <button onClick={() => setPanel("status")}><Activity size={15} /> System status</button>
      </div></footer>
      {(panel === "contact" || panel === "reset") && <AccountSupport initial={panel} workspace={kind} onClose={() => setPanel(null)} />}
      {panel === "registration" && <Registration onClose={() => setPanel(null)} />}
      {panel === "help" && <Modal title="Portal help" onClose={() => setPanel(null)}>
        <h3>What can I try?</h3><p>Switch between Applicant and Staff to explore how each workspace will be used. You can also replay the opening film.</p>
        <h3>Can I create an account?</h3><p>Applicants can select Sign up to register. New applicants can create an account and sign in with their password. Staff accounts are provisioned by an authorized administrator.</p>
        <h3>Who decides an application?</h3><p>The rule engine will explain its recommendation. An authorized administrator will review the evidence and record the final decision.</p>
      </Modal>}
      {panel === "status" && <Modal title="System status" onClose={() => setPanel(null)}><SystemStatus /></Modal>}
    </div>
  );
}
