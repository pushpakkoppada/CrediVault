import axios from "axios";
import { useEffect, useState, type FormEvent } from "react";
import { ClipboardList, Clock3, MapPin, PackageCheck, ShieldCheck, Truck } from "lucide-react";
import { FeatureIllustration } from "./FeatureIllustration";

const metrics = {
  received: { label: "Applications received", symbol: ClipboardList, tone: "blue" },
  pending: { label: "Pending", symbol: Clock3, tone: "amber" },
  on_courier: { label: "On courier", symbol: Truck, tone: "blue" },
  on_inspection: { label: "Under inspection", symbol: MapPin, tone: "violet" },
  done: { label: "Done", symbol: PackageCheck, tone: "teal" },
  approved: { label: "Approved applications · includes demo", symbol: ShieldCheck, tone: "teal" },
} as const;

export type ApplicationStage = keyof typeof metrics;

export function ApplicationSummary({ active, onSelect }: { active: ApplicationStage | null; onSelect: (stage: ApplicationStage) => void }) {
  const { data, error } = useWorkspaceData<Record<keyof typeof metrics, number>>("/api/v1/workspace-summary");
  return <section className="application-list-section" aria-label="Application overview">
    <h2>Application overview</h2>
    {error ? <p role="alert">Could not load application counts.</p> : !data ? <p role="status">Loading counts…</p> :
      <div className="application-metrics">{(Object.keys(metrics) as ApplicationStage[]).map((key, index) =>
        <button type="button" className={`metric-card metric-${key}`} aria-pressed={active === key} key={key} onClick={() => onSelect(key)}>
          <span className="metric-label"><FeatureIllustration symbol={metrics[key].symbol} metricIcon={index} tone={metrics[key].tone} size="compact" />{metrics[key].label}</span>
          <strong className="metric-value">{data[key].toLocaleString("en-IN")}</strong>
        </button>)}</div>}
  </section>;
}

function useWorkspaceData<T>(url: string, revision = 0): { data?: T; error?: boolean } {
  const [result, setResult] = useState<{ url: string; revision: number; data?: T; error?: boolean }>();
  useEffect(() => {
    const controller = new AbortController();
    axios.get<T>(url, { signal: controller.signal, timeout: 12000 })
      .then(({ data }) => { if (!controller.signal.aborted) setResult({ url, revision, data }); })
      .catch(() => { if (!controller.signal.aborted) setResult({ url, revision, error: true }); });
    return () => controller.abort();
  }, [url, revision]);
  return result?.url === url && result.revision === revision ? result : {};
}

const ratingLabels = {
  rating: "Overall experience", process_rating: "Application process",
  navigation_rating: "Website navigation", timeliness_rating: "Timeliness",
} as const;
type RatingCategory = keyof typeof ratingLabels;
const ratingCategories = Object.keys(ratingLabels) as RatingCategory[];

export function ApplicantFeedback() {
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const values = new FormData(form);
    setBusy(true);
    setNotice("");
    try {
      await axios.post("/api/v1/applicant-feedback", {
        ...Object.fromEntries(ratingCategories.map(key => [key, Number(values.get(key))])),
        message: values.get("message"),
      }, { timeout: 12000 });
      form.reset();
      setNotice("Feedback submitted to the administrator.");
    } catch {
      setNotice("Could not submit feedback. Please try again.");
    } finally { setBusy(false); }
  }
  return <section className="application-form-section" aria-label="Send feedback">
    <h2>Send feedback</h2>
    <form className="application-form" onSubmit={submit}>
      {ratingCategories.map(key => <label key={key}>{ratingLabels[key]}<select name={key} required defaultValue="">
        <option value="" disabled>Select a rating</option>
        {[5, 4, 3, 2, 1].map(value => <option key={value} value={value}>{value} out of 5</option>)}
      </select></label>)}
      <label className="application-purpose-field">Your feedback<textarea name="message" required rows={4} maxLength={2000} /></label>
      <button className="primary-button" type="submit" disabled={busy}>{busy ? "Sending…" : "Submit feedback"}</button>
      {notice && <p role="status">{notice}</p>}
    </form>
  </section>;
}

type Feedback = { id: number; name: string; email: string; rating: number; message: string; created_at: string; sample?: boolean } & Partial<Record<RatingCategory, number>>;

export function FeedbackInbox() {
  const [offset, setOffset] = useState(0);
  const { data, error } = useWorkspaceData<{ total: number; sample_raters?: number; feedback: Feedback[]; ratings: Partial<Record<RatingCategory, { average: number | null; people: number }>> }>(`/api/v1/applicant-feedback?offset=${offset}`);
  return <section className="application-list-section">
    <h2>Applicant feedback</h2>
    {error ? <p role="alert">Could not load feedback.</p> : !data ? <p role="status">Loading feedback…</p> :
      <>
        <dl className="application-metrics feedback-metrics">{ratingCategories.map(key => {
          const summary = data.ratings?.[key];
          return <div key={key}><dt>{ratingLabels[key]}</dt><dd className="rating-ring" style={{ backgroundImage: `conic-gradient(var(--ring-color) ${(summary?.average ?? 0) * 20}%, #dce8ee 0)` }}>
              <span>{summary?.average != null ? <>{summary.average.toFixed(1)}<small>/5</small></> : "—"}</span></dd>
            <small>{summary?.people ?? 0} people rated</small></div>;
        })}</dl>
        <p>{data.total.toLocaleString("en-IN")} submissions</p>
        {!!data.sample_raters && <p>Includes ratings from {data.sample_raters.toLocaleString("en-IN")} demo applicants.</p>}
        <div className="application-list">{data.feedback.map(row => <article className="application-card" key={row.id}>
          <h3>{row.name} · {row.rating}/5{row.sample ? " · Demo" : ""}</h3>
          <p>{row.email} · <time dateTime={row.created_at.replace(" ", "T") + "Z"}>{row.created_at} UTC</time></p>
          <p className="feedback-message">{row.message}</p>
          <p>{ratingCategories.filter(key => key !== "rating" && row[key] != null)
            .map(key => `${ratingLabels[key]} ${row[key]}/5`).join(" · ")}</p>
        </article>)}</div>
        {data.total > 25 && <div className="application-assignment">
          <button type="button" disabled={offset === 0} onClick={() => setOffset(offset - 25)}>Previous</button>
          <span>Page {offset / 25 + 1} of {Math.ceil(data.total / 25)}</span>
          <button type="button" disabled={offset + 25 >= data.total} onClick={() => setOffset(offset + 25)}>Next</button>
        </div>}
      </>}
  </section>;
}

const memberRoles = { field_officer: "Field Officer", district_admin: "District Administrator", state_admin: "State Administrator" };
type MemberRole = keyof typeof memberRoles;
type MemberDirectory = {
  members: { id: number; name: string; email: string; mobile: string; role: MemberRole; state: string; district: string | null; subdistrict: string | null }[];
  states: [number, string, string][];
  districts: [number, number, string][];
  subdistricts: [number, number, number, string][];
};

export function StaffMembers() {
  const [role, setRole] = useState<MemberRole>("field_officer");
  const [state, setState] = useState("");
  const [district, setDistrict] = useState("");
  const [revision, setRevision] = useState(0);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const { data, error } = useWorkspaceData<MemberDirectory>("/api/v1/staff-members", revision);
  async function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const values = new FormData(form);
    setBusy(true);
    setNotice("");
    try {
      await axios.post("/api/v1/staff-members", {
        name: values.get("name"), email: values.get("email"), mobile: values.get("mobile"),
        role, state: Number(state), district: district ? Number(district) : null,
        subdistrict: values.get("subdistrict") ? Number(values.get("subdistrict")) : null,
      }, { timeout: 12000 });
      form.reset();
      setRole("field_officer"); setState(""); setDistrict("");
      setRevision(revision + 1);
      setNotice("Member profile added.");
    } catch (cause) {
      const detail = axios.isAxiosError(cause) ? cause.response?.data?.detail : null;
      setNotice(typeof detail === "string" ? detail : "Could not add the member. Check the required details.");
    } finally { setBusy(false); }
  }
  return <section className="application-form-section workspace-form-panel" aria-labelledby="staff-members-heading">
    <div className="workspace-section-heading"><div>
      <h2 id="staff-members-heading">Staff members</h2>
      <p>Save contact details, role, and territory for each team member. Sign-in access is managed separately.</p>
    </div></div>
    {notice && <p role="status">{notice}</p>}
    {error ? <p role="alert">Could not load members.</p> : !data ? <p role="status">Loading members…</p> : <>
      <form className="application-form" onSubmit={add}>
        <label>Full name<input name="name" autoComplete="off" required minLength={2} maxLength={100} /></label>
        <label>Work email<input name="email" type="email" autoComplete="off" required maxLength={254} /></label>
        <label>Mobile number<input name="mobile" type="tel" inputMode="numeric" pattern="[0-9]{10}" maxLength={10} required /></label>
        <label>Role<select value={role} onChange={event => { setRole(event.target.value as MemberRole); setState(""); setDistrict(""); }}>
          {Object.entries(memberRoles).map(([code, label]) => <option value={code} key={code}>{label}</option>)}
        </select></label>
        <label>State or union territory<select value={state} required onChange={event => { setState(event.target.value); setDistrict(""); }}>
          <option value="">Select territory</option>
          {data.states.filter(([, , kind]) => role !== "state_admin" || kind === "S").map(([code, name]) => <option key={code} value={code}>{name}</option>)}
        </select></label>
        {role !== "state_admin" && <label>District<select value={district} disabled={!state} required onChange={event => setDistrict(event.target.value)}>
          <option value="">Select district</option>
          {data.districts.filter(([, parent]) => String(parent) === state).map(([code, , name]) => <option key={code} value={code}>{name}</option>)}
        </select></label>}
        {role === "field_officer" && <label className="application-purpose-field">Mandal or subdistrict<select key={district} name="subdistrict" defaultValue="" disabled={!district} required>
          <option value="">Select mandal or subdistrict</option>
          {data.subdistricts.filter(([, parent]) => String(parent) === district).map(([code, , , name]) => <option key={code} value={code}>{name}</option>)}
        </select></label>}
        <div className="workspace-form-actions"><button className="primary-button" type="submit" disabled={busy}>{busy ? "Adding…" : "Add member"}</button></div>
      </form>
      {data.members.length > 0 && <div className="application-list">{data.members.map(member => <article className="application-card" key={member.id}>
        <h3>{member.name} · {memberRoles[member.role]}</h3>
        <p>{member.email} · {member.mobile}</p>
        <p>{[member.subdistrict, member.district, member.state].filter(Boolean).join(", ")}</p>
      </article>)}</div>}
    </>}
  </section>;
}
