import { useEffect, useState, type FormEvent } from "react";
import axios from "axios";
import { Inbox, LifeBuoy } from "lucide-react";
import { Modal } from "./Modal";

function errorText(error: unknown) {
  const detail = axios.isAxiosError(error) && error.response?.data?.detail;
  return typeof detail === "string" ? detail : "Could not reach account support. Please try again.";
}

export function AccountSupport({ initial, workspace, onClose }: {
  initial: "contact" | "reset"; workspace: "applicant" | "staff"; onClose: () => void;
}) {
  const [mode, setMode] = useState<"contact" | "reset" | "redeem">(initial);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    setBusy(true); setNotice(""); setError("");
    try {
      if (mode === "redeem") {
        if (values.get("password") !== values.get("confirmation")) throw new Error("Passwords must match.");
        await axios.post("/api/v1/auth/reset-password", { code: String(values.get("code")).trim(), password: values.get("password") });
        setNotice("Password changed. Close this window and sign in with your new password.");
      } else {
        await axios.post("/api/v1/support", { kind: mode, workspace, email: values.get("email"), message: values.get("message") ?? "" });
        setNotice(mode === "contact" ? "Your message was sent to the administrator." : "Request received. An administrator can verify your account and share a single-use code through your registered contact.");
      }
      form.reset();
    } catch (cause) { setError(cause instanceof Error && !axios.isAxiosError(cause) ? cause.message : errorText(cause)); }
    finally { setBusy(false); }
  }
  return <Modal title={mode === "contact" ? "Contact an administrator" : "Reset your password"} onClose={onClose}>
    <form className="support-form" key={mode} onSubmit={submit}>
      {mode === "redeem" ? <>
        <label>Reset code<input name="code" required autoComplete="one-time-code" /></label>
        <label>New password<input name="password" type="password" minLength={12} maxLength={128} required autoComplete="new-password" /></label>
        <label>Confirm new password<input name="confirmation" type="password" required autoComplete="new-password" /></label>
      </> : <>
        <label>{workspace === "staff" ? "Staff" : "Applicant"} email address<input name="email" type="email" required autoComplete="email" /></label>
        {mode === "contact" && <label>Message<textarea name="message" rows={4} required maxLength={2000} /></label>}
      </>}
      <button className="primary-button" disabled={busy}>{mode === "contact" ? "Send message" : mode === "reset" ? "Request a reset code" : "Set new password"}</button>
    </form>
    {mode !== "contact" && <button className="forgot-password-link" disabled={busy} onClick={() => {setMode(mode === "reset" ? "redeem" : "reset"); setNotice(""); setError("");}}>
      {mode === "reset" ? "I have a reset code" : "Request a new code"}</button>}
    {notice && <p role="status">{notice}</p>}{error && <p role="alert">{error}</p>}
  </Modal>;
}

type Ticket = { id: number; kind: string; workspace: string; email: string; message: string; issued: boolean };
export function SupportInbox() {
  const [rows, setRows] = useState<Ticket[]>([]);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [code, setCode] = useState<{ ticket: number; value: string } | null>(null);
  async function load() {
    try { setRows((await axios.get<Ticket[]>("/api/v1/support")).data); }
    catch (e) { setError(errorText(e)); }
  }
  useEffect(() => { void load(); }, []);
  async function act(row: Ticket, action: "close" | "code") {
    if (action === "code" && !window.confirm("Have you independently verified the account holder? Deliver the code only through the account’s registered contact.")) return;
    setBusy(true); setError(""); setCode(null);
    try {
      const { data } = await axios.post("/api/v1/support/" + row.id + "/" + action);
      if (action === "code") setCode({ ticket: row.id, value: data.code });
      await load();
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  }
  return <section className="application-form-section account-support-panel">
    <div className="account-support-heading"><span className="account-support-icon"><LifeBuoy size={22} aria-hidden="true" /></span><div><span className="public-eyebrow">Admin Control Center</span><h2>Account support</h2><p>Review password reset and contact requests in one place.</p></div></div>
    {error && <p role="alert">{error}</p>}
    {!rows.length && !error && <div className="account-support-empty"><span><Inbox size={28} aria-hidden="true" /></span><div><h3>All caught up</h3><p>No open requests right now. New support messages will appear here.</p></div></div>}
    {rows.map(row => <article className="application-card" key={row.id}>
      <h3>{row.kind === "reset" ? "Password reset" : "Contact request"}</h3>
      <p>{row.email} · {row.workspace}</p>{row.message && <p>{row.message}</p>}
      {row.kind === "contact" && <a className="secondary-button" href={"mailto:" + row.email}>Reply by email</a>}
      {row.kind === "reset" && <button className="secondary-button" disabled={busy} onClick={() => void act(row, "code")}>{row.issued ? "Replace reset code" : "Issue reset code"}</button>}
      {code?.ticket === row.id && <p role="status">Valid for 30 minutes <code className="reset-code">{code.value}</code></p>}
      <button className="secondary-button" disabled={busy} onClick={() => void act(row, "close")}>{row.kind === "reset" ? "Close and revoke" : "Mark handled"}</button>
    </article>)}
  </section>;
}
