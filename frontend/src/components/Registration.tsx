import { useState, type FormEvent } from "react";
import axios from "axios";
import { Modal } from "./Modal";

export function Registration({ onClose }: { onClose: () => void }) {
  const preview = window.location.protocol === "file:" ||
    document.querySelector('meta[name="credivault-portable"]') !== null;
  const [created, setCreated] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [email, setEmail] = useState("");

  async function submitRegistration(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    setError("");
    if (!String(data.get("full_name")).trim()) {
      setError("Enter your full name.");
      return;
    }
    if (data.get("password") !== data.get("confirmation")) {
      setError("Passwords must match. Enter the same password in both fields.");
      form.querySelector<HTMLInputElement>('[name="confirmation"]')?.focus();
      return;
    }
    setEmail(String(data.get("email")).trim());
    if (preview) {
      setCreated(true);
      return;
    }
    setBusy(true);
    try {
      const result = await axios.post("/api/v1/registrations", {
        ...Object.fromEntries(data), consent: data.has("consent"),
      }, { timeout: 12000 });
      if (result.status !== 201 || result.data?.status !== "created") {
        throw new Error("Unexpected registration response");
      }
      setCreated(true);
    } catch (cause) {
      const status = axios.isAxiosError(cause) ? cause.response?.status : null;
      if (status === 409) setError("An account already uses these contact details.");
      else if (status === 422) setError("Check your name, email, mobile number and password.");
      else setError("Could not create your account. Check that CrediVault and its database are running.");
    } finally {
      setBusy(false);
    }
  }

  return <Modal title="Applicant sign up" onClose={onClose}>
    {created ? <>
      <p role="status">{preview
        ? "Preview complete. Entries were discarded. In the full app, sign-up creates an account without a verification code."
        : <>Your account for <strong>{email}</strong> is ready. Sign in with your email and password.</>}</p>
      <button className="primary-button" onClick={onClose}>Return to sign-in</button>
    </> : <form className="registration" onSubmit={submitRegistration} autoComplete={preview ? "off" : "on"}>
      {preview && <p className="preview-note">Offline preview. Entries stay on this page.</p>}
      <label>Full name<input name="full_name" required maxLength={100} autoComplete={preview ? "off" : "name"} /></label>
      <label>Email address<input name="email" type="email" required maxLength={254} autoComplete={preview ? "off" : "email"} /></label>
      <label>Mobile number (+91)<input name="mobile" type="tel" required pattern="[6-9][0-9]{9}" maxLength={10}
        placeholder="10-digit mobile number" autoComplete={preview ? "off" : "tel-national"} /></label>
      <label>Password<input name="password" type="password" required minLength={12} maxLength={128}
        autoComplete="new-password" aria-describedby="signup-password-hint" /></label>
      <small id="signup-password-hint">Use 12 to 128 characters.</small>
      <label>Confirm password<input name="confirmation" type="password" required maxLength={128} autoComplete="new-password" /></label>
      <label className="registration-consent"><input name="consent" type="checkbox" required />
        I agree to CrediVault using these details to create my applicant account.</label>
      {error && <p role="alert">{error}</p>}
      <button type="submit" className="primary-button" disabled={busy}>{busy ? "Creating account…" : preview ? "Try sign up" : "Create account"}</button>
    </form>}
  </Modal>;
}
