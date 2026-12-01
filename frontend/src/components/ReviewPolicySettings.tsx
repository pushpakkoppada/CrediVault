import { useEffect, useState, type FormEvent } from "react";
import axios from "axios";

type Policy = { loan_category: string; minimum_monthly_income: number; version: number };
const categories = ["personal", "home", "education", "vehicle", "business", "agriculture", "medical"];

export function ReviewPolicySettings() {
  const [policies, setPolicies] = useState<Policy[]>([]);
  const [category, setCategory] = useState("personal");
  const [amount, setAmount] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  async function load() {
    try {
      const { data } = await axios.get<Policy[]>("/api/v1/review-policies", { timeout: 12000 });
      setPolicies(data);
    } catch { setError("Review policies could not be loaded."); }
  }
  useEffect(() => { void load(); }, []);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage(""); setError("");
    try {
      await axios.put(`/api/v1/review-policies/${category}`, { minimum_monthly_income: Number(amount) }, { timeout: 12000 });
      setMessage("Policy saved. Staff assessments will use the new version.");
      await load();
    } catch { setError("Policy could not be saved. Check the amount and try again."); }
  }

  return <section className="application-form-section workspace-form-panel" aria-labelledby="review-criteria-heading">
    <div className="workspace-section-heading"><div><span className="public-eyebrow">Policy settings</span><h2 id="review-criteria-heading">Review criteria</h2>
      <p>Configure an informational monthly income threshold by loan category. This does not determine approval.</p></div></div>
    <form className="application-form" onSubmit={save}>
      <label>Loan category<select value={category} onChange={event => setCategory(event.target.value)}>{categories.map(item => <option key={item} value={item}>{item[0].toUpperCase() + item.slice(1)}</option>)}</select></label>
      <label>Minimum monthly income (₹)<input type="number" min="0" max="100000000" step="1000" value={amount} onChange={event => setAmount(event.target.value)} required /></label>
      <div className="workspace-form-actions"><button className="primary-button" type="submit">Save review criteria</button></div>
    </form>
    {message && <p role="status">{message}</p>}{error && <p role="alert">{error}</p>}
    {!!policies.length && <ul className="review-policy-list">{policies.map(policy => <li key={policy.loan_category}><strong>{policy.loan_category}</strong><span>₹{policy.minimum_monthly_income.toLocaleString("en-IN")} · version {policy.version}</span></li>)}</ul>}
  </section>;
}
