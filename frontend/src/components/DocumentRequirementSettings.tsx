import { useEffect, useRef, useState, type FormEvent } from "react";
import axios from "axios";

type Classification = "mandatory" | "conditional" | "optional" | "not_applicable";
type RequirementSetting = {
  id: string;
  label: string;
  custom?: boolean;
  default_classification: Classification | "contextual";
  override_classification: Classification | null;
  effective_classification: Classification | "contextual";
};

const categories = ["personal", "home", "education", "vehicle", "business", "agriculture", "medical"];
const choices: Array<[Classification, string]> = [
  ["mandatory", "Mandatory"], ["conditional", "Conditional"],
  ["optional", "Optional"], ["not_applicable", "Not applicable"],
];
const title = (value: string) => value.replaceAll("_", " ").replace(/\b\w/g, letter => letter.toUpperCase());

export function DocumentRequirementSettings() {
  const [category, setCategory] = useState("education");
  const [items, setItems] = useState<RequirementSetting[]>([]);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState<string | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const latestLoad = useRef(0);
  async function load(selected = category) {
    const request = ++latestLoad.current;
    setError("");
    try {
      const { data } = await axios.get<RequirementSetting[]>(`/api/v1/document-requirement-policies/${selected}`, { timeout: 12000 });
      if (request !== latestLoad.current) return;
      setItems(data);
      setDrafts(Object.fromEntries(data.map(item => [item.id, item.override_classification ?? ""])));
    } catch { if (request === latestLoad.current) setError("Document requirement settings could not be loaded."); }
  }
  useEffect(() => { void load(category); }, [category]);

  async function save(id: string) {
    setSaving(id); setMessage(""); setError("");
    try {
      const classification = drafts[id] ?? "";
      if (classification) {
        await axios.put(`/api/v1/document-requirement-policies/${category}/${id}`, { classification }, { timeout: 12000 });
      } else {
        await axios.delete(`/api/v1/document-requirement-policies/${category}/${id}`, { timeout: 12000 });
      }
      setMessage(`${items.find(item => item.id === id)?.label ?? "Proof"} setting saved.`);
      await load(category);
    } catch { setError("The proof setting could not be saved. Try again."); }
    finally { setSaving(null); }
  }

  async function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setSaving("new"); setError(""); setMessage("");
    try {
      await axios.post(`/api/v1/document-requirement-policies/${category}`, { label: data.get("label"), classification: data.get("classification") });
      form.reset(); setMessage("Proof added to the category checklist."); await load();
    } catch (cause) {
      setError(axios.isAxiosError(cause) && cause.response?.status === 409 ? "A proof with this name already exists." : "Could not add this proof.");
    } finally { setSaving(null); }
  }

  async function remove(item: RequirementSetting) {
    if (!window.confirm(`Remove ${item.label} from the ${category} checklist? Existing uploads are kept.`)) return;
    setSaving(item.id); setError(""); setMessage("");
    try {
      const url = `/api/v1/document-requirement-policies/${category}/${item.id}`;
      if (item.custom) await axios.delete(url);
      else await axios.put(url, { classification: "not_applicable" });
      setMessage("Proof removed from the applicant checklist."); await load();
    } catch { setError("Could not remove this proof."); }
    finally { setSaving(null); }
  }

  return <section className="application-form-section workspace-form-panel document-policy-settings" aria-labelledby="document-policy-heading">
    <div className="workspace-section-heading"><div><span className="public-eyebrow">Main Administrator</span><h2 id="document-policy-heading">Document requirements</h2>
      <p>Set proof requirements for the entire loan category. Choose “Use default rules” to restore the requirement based on the applicant’s circumstances.</p></div></div>
    <label>Loan category<select value={category} disabled={saving !== null} onChange={event => { ++latestLoad.current; setItems([]); setMessage(""); setCategory(event.target.value); }}>{categories.map(item => <option key={item} value={item}>{title(item)}</option>)}</select></label>
    <form className="custom-proof-form" onSubmit={add}>
      <label>Proof name<input required name="label" maxLength={100} placeholder="e.g. CIBIL score image" /></label>
      <label>Requirement<select name="classification">{choices.filter(([v]) => v !== "not_applicable").map(([v, label]) => <option key={v} value={v}>{label}</option>)}</select></label>
      <button className="primary-button" disabled={saving !== null}>Add proof</button>
    </form>
    {message && <p role="status">{message}</p>}{error && <p role="alert" className="documents-error">{error}</p>}
    <div className="document-policy-list">
      {items.map(item => <article className="document-policy-row" key={item.id}>
        <div><strong>{item.label}</strong><small>{item.custom ? "Custom proof" : "Default: " + (item.default_classification === "contextual" ? "Context-dependent" : title(item.default_classification))} · Current: {title(item.effective_classification)}</small></div>
        <div className="document-policy-controls">
        <select aria-label={`Requirement for ${item.label}`} value={drafts[item.id] ?? ""} onChange={event => setDrafts(current => ({ ...current, [item.id]: event.target.value }))}>
          {!item.custom && <option value="">Use default rules</option>}
          {choices.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
        <button type="button" className="secondary-button" disabled={saving !== null || (drafts[item.id] ?? "") === (item.override_classification ?? "")} onClick={() => void save(item.id)}>
          {saving === item.id ? "Saving…" : "Save"}
        </button>
        <button type="button" className="secondary-button" disabled={saving !== null || (!item.custom && item.effective_classification === "not_applicable")} onClick={() => void remove(item)}>Remove</button>
        </div>
      </article>)}
      {!items.length && !error && <p>Loading proof types…</p>}
    </div>
  </section>;
}
