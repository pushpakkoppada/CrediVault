import axios from "axios";
import { useEffect, useState } from "react";
import type { ApplicationStage } from "./WorkspaceOperations";

type DemoApplication = {
  id: string;
  name: string;
  category: string;
  amount: number;
  purpose: string;
  tenure: number;
  status: string;
  submitted_on: string;
  state_name: string;
  district_name: string;
  subdistrict_name: string;
  review_role: "admin_department" | "district_admin" | "state_admin" | "main_admin";
  address?: string;
  application_id?: string;
};

const roles = { district_admin: "District Officer", state_admin: "State-level Officer", admin_department: "Administrative Department", main_admin: "Main Administrator" };
const statuses: Record<string, string> = {
  submitted: "Submitted", in_review: "In review", on_courier: "On courier", on_inspection: "On inspection",
  information_requested: "More information requested", review_completed: "Review completed", approved: "Approved · Demo",
};
const pageSize = 25;
const money = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });

export function DemoApplications({ applicant = false, admin = false, title, stage }: { applicant?: boolean; admin?: boolean; title?: string; stage?: ApplicationStage }) {
  const [page, setPage] = useState(0);
  const [inspecting, setInspecting] = useState<string | null>(null);
  const [result, setResult] = useState<{ total: number; applications: DemoApplication[] } | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    axios.get("/api/v1/demo-applications", {
      params: { offset: page * pageSize, limit: pageSize, stage },
      signal: controller.signal, timeout: 12000,
    }).then(({ data }) => setResult(data)).catch(() => {
      if (!controller.signal.aborted) setError(true);
    });
    return () => controller.abort();
  }, [page, stage]);

  function goToPage(next: number) {
    setError(false);
    setResult(null);
    setPage(next);
  }

  return <section className="application-list-section" aria-label="Loan applications">
    {applicant && <span className="public-eyebrow">Demo only</span>}
    <div className="workspace-section-heading"><div>
      <h2>{title ?? (applicant ? "Your applications" : "Loan applications")}</h2>
      {result && !applicant && <p>{result.total.toLocaleString("en-IN")} applications in your view</p>}
    </div></div>
    {error ? <p role="alert">Could not load applications. Refresh to try again.</p> : !result ? <p role="status">Loading applications…</p>
      : result.total === 0 ? <p>No applications in this view.</p> : <>
        <div className="demo-applications-table-wrap"><table className="demo-applications-table">
          <thead><tr><th>Name</th><th>Category</th><th>Status</th><th>Amount asked</th><th>Address</th>{admin && <th>Inspect</th>}</tr></thead>
          <tbody>{result.applications.map(row => <tr key={row.id}>
            <td>{row.name}</td><td>{row.category}</td><td><span className={`application-status status-${row.status}`}>{statuses[row.status]}</span></td>
            <td>{money.format(row.amount)}</td><td>{row.address ?? [row.subdistrict_name, row.district_name, row.state_name].filter(Boolean).join(", ")}</td>
            {admin && <td><button type="button" className="inspection-toggle" aria-expanded={inspecting === row.id}
              onClick={() => setInspecting(inspecting === row.id ? null : row.id)}>Inspect</button></td>}
          </tr>)}</tbody>
          {admin && result.applications.filter(row => inspecting === row.id).map(row => <tfoot key={row.id}><tr>
            <td className="inspection-detail" colSpan={6}><strong>Application inspection · {row.id}</strong>
              <span>Requested {money.format(row.amount)} · {roles[row.review_role]}</span>
              <span>Physical verification: {row.amount < 200_000 ? "Not mandatory" : row.amount < 1_000_000 ? "Simple" : "Enhanced"}</span>
              <span>Purpose: {row.purpose}</span>
              {row.application_id ? <ApplicationDocumentList applicationId={row.application_id} /> : <span>No applicant uploads are attached to this sample.</span>}
            </td>
          </tr></tfoot>)}
        </table></div>
        {result.total > pageSize && <div className="application-assignment">
          <button type="button" disabled={page === 0} onClick={() => goToPage(page - 1)}>Previous</button>
          <span>Page {page + 1} of {Math.ceil(result.total / pageSize)}</span>
          <button type="button" disabled={(page + 1) * pageSize >= result.total} onClick={() => goToPage(page + 1)}>Next</button>
        </div>}
      </>}
  </section>;
}

export function ApplicationDocumentList({ applicationId }: { applicationId: string }) {
  const [documents, setDocuments] = useState<{ id: string; original_filename: string; content_type: string; size_bytes: number; uploaded_by_staff_id?: number | null }[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    axios.get(`/api/v1/applications/${applicationId}/documents`, { signal: controller.signal })
      .then(({ data }) => setDocuments(data))
      .catch(() => { if (!controller.signal.aborted) setError("Applicant documents could not be loaded."); });
    return () => controller.abort();
  }, [applicationId]);
  return <div className="inspection-documents">
    {error ? <span role="alert">{error}</span> : documents === null ? <span role="status">Loading documents…</span> :
      [false, true].map(field => {
        const files = documents.filter(file => Boolean(file.uploaded_by_staff_id) === field);
        return <section key={String(field)}><h4>{field ? "Field officer evidence" : "Applicant uploads"} ({files.length})</h4>
          {!files.length && <p>No files uploaded.</p>}
          {files.map(file => {
            const url = `/api/v1/applications/${applicationId}/documents/${file.id}/download`;
            return <div className="inspection-file" key={file.id}>
              {file.content_type.startsWith("image/") && <img loading="lazy" src={url + "?inline=true"} alt={file.original_filename} />}
              <span>{file.original_filename} · {Math.max(1, Math.round(file.size_bytes / 1024))} KB</span>
              <a href={url + "?inline=true"} target="_blank" rel="noopener noreferrer">View file</a>
              <a href={url} download>Download</a>
            </div>;
          })}</section>;
      })}
  </div>;
}
