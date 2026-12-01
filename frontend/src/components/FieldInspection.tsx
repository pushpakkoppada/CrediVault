import { useEffect, useState, type FormEvent } from "react";
import axios from "axios";
import { ApplicationDocumentList } from "./DemoApplications";

type Inspection = {
  officer: string | null; officer_id: number | null; completed_at: string | null; findings: string | null;
  can_assign: boolean; can_submit: boolean; officers: { id: number; name: string }[];
};

export function FieldInspection({ applicationId }: { applicationId: string }) {
  const path = "/api/v1/applications/" + applicationId;
  const [details, setDetails] = useState<Inspection | null>(null);
  const [version, setVersion] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    axios.get<Inspection>(path + "/inspection", { signal: controller.signal })
      .then(({ data }) => setDetails(data))
      .catch(() => { if (!controller.signal.aborted) setError("Inspection details could not be loaded."); });
    return () => controller.abort();
  }, [path, version]);
  async function submit(event: FormEvent<HTMLFormElement>, action: "assign" | "upload" | "complete") {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    setBusy(true); setError(""); setNotice("");
    try {
      if (action === "assign") {
        await axios.put(path + "/inspection", { officer_id: Number(values.get("officer")) });
        setNotice("Inspection assigned.");
      } else if (action === "upload") {
        const file = values.get("evidence") as File;
        await axios.post(path + "/documents", file, { headers: { "Content-Type": file.type, "X-Document-Name": encodeURIComponent(file.name) } });
        setNotice("Field evidence uploaded.");
      } else {
        await axios.post(path + "/inspection/complete", { findings: values.get("findings") });
        setNotice("Inspection completed.");
      }
      form.reset(); setVersion(v => v + 1);
    } catch (cause) {
      const message = axios.isAxiosError(cause) && cause.response?.data?.detail;
      setError(typeof message === "string" ? message : "Could not save this inspection change.");
    } finally { setBusy(false); }
  }
  return <div className="inspection-workflow">
    <ApplicationDocumentList key={version} applicationId={applicationId} />
    <h4>Field inspection</h4>
    {details && <p>{details.officer ? (details.completed_at ? "Completed by " : "Assigned to ") + details.officer : "No field officer assigned."}</p>}
    {details?.findings && <p><strong>Findings</strong> {details.findings}</p>}
    {details?.can_assign && (details.officers.length ? <form className="support-form" onSubmit={e => void submit(e, "assign")}>
      <label>Field officer<select name="officer" required defaultValue={details.officer_id ?? ""} key={details.officer_id}>
        <option value="" disabled>Select an officer</option>{details.officers.map(o => <option value={o.id} key={o.id}>{o.name}</option>)}</select></label>
      <button className="secondary-button" disabled={busy}>Assign inspection</button>
    </form> : <p>No active field officer covers this application’s location.</p>)}
    {details?.can_submit && <>
      <form className="support-form" onSubmit={e => void submit(e, "upload")}>
        <label>Field evidence · PDF, JPG or PNG, up to 10 MB<input required type="file" name="evidence" accept=".pdf,.png,.jpg,.jpeg" /></label>
        <button className="secondary-button" disabled={busy}>Upload field evidence</button>
      </form>
      <form className="support-form" onSubmit={e => void submit(e, "complete")}>
        <label>Inspection findings<textarea name="findings" required maxLength={2000} /></label>
        <button className="primary-button" disabled={busy}>Complete inspection</button>
      </form></>}
    {error && <p role="alert">{error}</p>}{notice && <p role="status">{notice}</p>}
  </div>;
}
