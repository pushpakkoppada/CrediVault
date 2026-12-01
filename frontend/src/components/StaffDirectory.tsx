import { useEffect, useState } from "react";
import axios from "axios";
import { ArrowLeft, ArrowRight, Search, UsersRound } from "lucide-react";

type LocationOption = { code: number; name: string };
type AccountRow = {
  name: string;
  email: string;
  role_title?: string;
  state_name?: string | null;
  district_name?: string | null;
  subdistrict_name?: string | null;
  reports_to?: string | null;
  active?: boolean;
  mobile?: string;
  registered_at?: string;
};
type DirectoryPage = {
  snapshot: string | null;
  total: number;
  role_counts?: Record<string, number>;
  states: LocationOption[];
  districts: LocationOption[];
  officers?: AccountRow[];
  applicants?: AccountRow[];
};

const pageSize = 25;

function DirectoryPanel({ kind, demoOnly }: { kind: "staff" | "applicant"; demoOnly: boolean }) {
  const staff = kind === "staff";
  const [source, setSource] = useState<"demo" | "live">("demo");
  const demo = source === "demo";
  const [role, setRole] = useState("");
  const [state, setState] = useState("");
  const [district, setDistrict] = useState("");
  const [query, setQuery] = useState("");
  const [offset, setOffset] = useState(0);
  const [directory, setDirectory] = useState<DirectoryPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(false);
    const timer = window.setTimeout(async () => {
      try {
        const response = await axios.get<DirectoryPage>(`/api/v1/${kind}-directory`, {
          signal: controller.signal,
          timeout: 12000,
          params: { source, role: staff ? role || undefined : undefined, state: state || undefined, district: district || undefined, q: query, offset, limit: pageSize },
        });
        if (!controller.signal.aborted) setDirectory(response.data);
      } catch {
        if (!controller.signal.aborted) setError(true);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }, 150);
    return () => { window.clearTimeout(timer); controller.abort(); };
  }, [district, kind, offset, query, role, source, staff, state]);

  const title = staff ? "Staff directory" : "Applicant directory";
  const columns = demo
    ? staff ? ["Role", "State or union territory", "District", "Mandal or subdistrict", "Reports to"]
      : ["State or union territory", "District", "Mandal or subdistrict"]
    : staff ? ["Role", "State or union territory", "District", "Mandal or subdistrict", "Account status"] : ["Mobile", "Registered"];
  const entries = staff ? directory?.officers : directory?.applicants;
  const roleCounts = directory?.role_counts;
  return <section aria-labelledby="account-directory-title">
    <div className="workspace-section-heading"><div>
      <h2 id="account-directory-title">{title}</h2>
      <p>{demo ? "Browse accounts by state, district, and mandal or subdistrict." : "Browse registered portal accounts."}</p>
    </div></div>
    {staff && roleCounts && <dl className="application-metrics roster-metrics">
      <div><dt>Total staff</dt><dd>{Object.values(roleCounts).reduce((total, count) => total + count, 0).toLocaleString("en-IN")}</dd></div>
      {[["main_admin", "Main administrators"], ["state_admin", "State administrators"], ["district_admin", "District administrators"], ["field_officer", "Field officers"]].map(([code, label]) =>
        <div key={code}><dt>{label}</dt><dd>{(roleCounts[code] ?? 0).toLocaleString("en-IN")}</dd></div>)}
    </dl>}
    <div className="staff-directory-filters">
      <label>Search {staff ? "staff" : "applicants"} <span><Search size={17} /><input value={query} maxLength={120} placeholder={demo ? "Name, email, or location" : staff ? "Name or email" : "Name, email, or mobile"} onChange={event => { setQuery(event.target.value); setOffset(0); }} /></span></label>
      {!demoOnly && <label>Account type <select value={source} onChange={event => {
        setSource(event.target.value === "live" ? "live" : "demo"); setState(""); setDistrict(""); setOffset(0); setDirectory(null);
      }}><option value="demo">Territory directory</option><option value="live">Portal accounts</option></select></label>}
      {staff && <label>Role <select value={role} onChange={event => { setRole(event.target.value); setOffset(0); }}>
        <option value="">All roles</option><option value="field_officer">Field Officer</option>
        <option value="district_admin">District Administrator</option><option value="state_admin">State Administrator</option>
        <option value="main_admin">Main Administrator</option>
      </select></label>}
      {demo && <><label>State or union territory <select value={state} onChange={event => { setState(event.target.value); setDistrict(""); setOffset(0); }}>
        <option value="">All locations</option>{directory?.states.map(item => <option key={item.code} value={item.code}>{item.name}</option>)}
      </select></label>
      <label>District <select value={district} disabled={!state} onChange={event => { setDistrict(event.target.value); setOffset(0); }}>
        <option value="">All districts</option>{directory?.districts.map(item => <option key={item.code} value={item.code}>{item.name}</option>)}
      </select></label></>}
    </div>
    <p role={error ? "alert" : "status"} className="staff-directory-count">
      {error ? "Could not load the directory." : loading ? "Loading directory…" : `${directory?.total.toLocaleString("en-IN") ?? "0"} matching accounts${directory?.snapshot ? ` · LGD snapshot ${directory.snapshot}` : ""}`}
    </p>
    {!error && directory && directory.total > 0 && <>
      <div className={demo ? "staff-directory-scroll" : "staff-directory-scroll is-live"} role="region" aria-label={`${title} results`} tabIndex={0} aria-busy={loading}>
        <table>
          <thead><tr>{["Name and sign-in email", ...columns].map(column => <th key={column} scope="col">{column}</th>)}</tr></thead>
          <tbody>{entries?.map(account => <tr key={account.email}>
            <th scope="row">{account.name}<small>{account.email}</small></th>
            {staff && <td>{account.role_title}</td>}
            {demo ? <><td>{account.state_name ?? "—"}</td><td>{account.district_name ?? "—"}</td>
              <td>{account.subdistrict_name ?? "—"}</td>{staff && <td>{account.reports_to ?? "—"}</td>}</>
              : staff ? <><td>{account.state_name ?? "—"}</td><td>{account.district_name ?? "—"}</td>
                <td>{account.subdistrict_name ?? "—"}</td><td>{account.active ? "Active" : "Inactive"}</td></> : <><td>{account.mobile}</td>
                <td>{account.registered_at && new Date(account.registered_at).toLocaleDateString("en-IN")}</td></>}
          </tr>)}</tbody>
        </table>
      </div>
      <div className="staff-directory-pages">
        <button type="button" className="secondary-button" disabled={loading || offset === 0} onClick={() => setOffset(Math.max(0, offset - pageSize))}><ArrowLeft size={16} /> Previous</button>
        <span>{offset + 1}–{Math.min(directory.total, offset + pageSize)} of {directory.total.toLocaleString("en-IN")}</span>
        <button type="button" className="secondary-button" disabled={loading || offset + pageSize >= directory.total} onClick={() => setOffset(offset + pageSize)}>Next <ArrowRight size={16} /></button>
      </div>
    </>}
  </section>;
}

export function StaffDirectory({ mainAdministrator, demoOnly }: { mainAdministrator: boolean; demoOnly: boolean }) {
  const [kind, setKind] = useState<"staff" | "applicant">("staff");
  return <div className="staff-directory">
    {mainAdministrator && <nav className="directory-switch" aria-label="Account directories">
      <button type="button" aria-pressed={kind === "staff"} onClick={() => setKind("staff")}><UsersRound size={17} /> Staff</button>
      <button type="button" aria-pressed={kind === "applicant"} onClick={() => setKind("applicant")}><UsersRound size={17} /> Applicants</button>
    </nav>}
    <DirectoryPanel key={kind} kind={kind} demoOnly={demoOnly} />
  </div>;
}
