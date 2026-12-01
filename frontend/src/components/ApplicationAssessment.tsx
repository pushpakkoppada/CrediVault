import { Fragment, useState, type FormEvent } from "react";
import axios from "axios";

type CrediMateReport = {
  application: {
    loan_category: string; purpose: string; requested_amount: number; tenure_months: number;
    reported_monthly_income: number; employment_type: string; status: string;
    document_context: Record<string, string | number | boolean>;
  };
  documents: { label: string; review_status: string; version: number }[];
  next_actions: { action: string; evidence: string[] }[];
};

type Assessment = {
  rule_set_version: string;
  result: string;
  checks: { name: string; status: string; reason: string }[];
  fired_rules?: { id: string; title: string; priority: number; explanation: string }[];
  missing_information?: { type: string; items: string[] }[];
  bayesian_risk?: {
    risk_probability: number;
    lower_risk_probability: number;
    prior_counts: Record<string, number>;
    training_case_count: number;
    synthetic_training_data: boolean;
    evidence_used: { feature: string; observed_value: string; likelihood_by_class: Record<string, number> }[];
    missing_evidence: string[];
    evidence_coverage: number;
    uncertain: boolean;
    interpretation: string;
  };
  created_at?: string;
  assessed_by_name?: string;
  id?: string;
  credimate_report?: CrediMateReport | null;
};

type WhatIfResult = { baseline: Assessment; scenario: Assessment; saved: false };

const rupees = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });
const label = (value: string) => value.replaceAll("_", " ");

function ReportSummary({ report }: { report: CrediMateReport }) {
  const { application, documents, next_actions } = report;
  const displayValue = (value: unknown): string => {
    if (typeof value === "boolean") return value ? "Yes" : "No";
    if (value && typeof value === "object") return Object.values(value).map(displayValue).join(", ");
    return label(String(value ?? ""));
  };
  return <section className="credimate-staff-report" aria-label="CrediMate staff report">
    <h4>CrediMate staff report</h4>
    <p>Decision support for authorized staff. An authorized officer makes the lending decision.</p>
    <dl>
      <dt>Loan request</dt><dd>{application.loan_category} · {rupees.format(application.requested_amount)} · {application.tenure_months} months</dd>
      <dt>Submitted purpose</dt><dd>{application.purpose}</dd>
      <dt>Reported employment and monthly income</dt><dd>{label(application.employment_type)} · {rupees.format(application.reported_monthly_income)}</dd>
      <dt>Application status</dt><dd>{label(application.status)}</dd>
      {Object.entries(application.document_context).map(([key, value]) => <Fragment key={key}>
        <dt>{label(key)}</dt><dd>{displayValue(value)}</dd>
      </Fragment>)}
    </dl>
    <h4>Latest document versions</h4>
    {documents.length ? <ul>{documents.map((doc, index) => <li key={index}>{doc.label} · {label(doc.review_status)} · version {doc.version}</li>)}</ul>
      : <p>No classified documents were recorded.</p>}
    <h4>Suggested verification steps</h4>
    <ul>{next_actions.map(item => <li key={item.action}><strong>{item.action}</strong> {item.evidence.join(", ")}</li>)}</ul>
  </section>;
}

export function ApplicationAssessment({ applicationId, monthlyIncome }: { applicationId: string; monthlyIncome: number }) {
  const [assessment, setAssessment] = useState<Assessment | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(false);
  const [history, setHistory] = useState<Assessment[]>([]);
  const [showHistory, setShowHistory] = useState(false);
  const [historyLoaded, setHistoryLoaded] = useState(false);
  const [whatIfIncome, setWhatIfIncome] = useState(String(monthlyIncome));
  const [whatIfEmi, setWhatIfEmi] = useState("");
  const [whatIfCredit, setWhatIfCredit] = useState("");
  const [whatIfCashflow, setWhatIfCashflow] = useState("");
  const [whatIfResult, setWhatIfResult] = useState<WhatIfResult | null>(null);

  async function runChecks() {
    setAssessment(null);
    setLoading(true);
    setError(false);
    try {
      const { data } = await axios.post<Assessment>(`/api/v1/applications/${applicationId}/assessment`, {}, { timeout: 12000 });
      setAssessment(data);
      setHistory(items => [data, ...items.filter(item => item.id !== data.id)]);
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }

  async function loadHistory() {
    setShowHistory(value => !value);
    if (historyLoaded) return;
    try {
      const { data } = await axios.get<Assessment[]>(`/api/v1/applications/${applicationId}/assessment-history`, { timeout: 12000 });
      setHistory(data);
      setHistoryLoaded(true);
    } catch { setError(true); }
  }

  async function runWhatIf(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(false);
    try {
      const payload: Record<string, string | number> = {};
      if (whatIfIncome !== "") payload.monthly_income = Number(whatIfIncome);
      if (whatIfEmi) payload.emi_burden_band = whatIfEmi;
      if (whatIfCredit) payload.credit_history = whatIfCredit;
      if (whatIfCashflow) payload.bank_cashflow = whatIfCashflow;
      const { data } = await axios.post<WhatIfResult>(`/api/v1/applications/${applicationId}/assessment/what-if`, payload, { timeout: 12000 });
      setWhatIfResult(data);
    } catch { setError(true); }
  }

  return <details className="application-review-checks">
    <summary><strong>CrediMate report and eligibility checks</strong></summary>
    <p className="assessment-intro">Generate a report from the recorded application and review evidence.</p>
    <button className="documents-toggle" type="button" disabled={loading} onClick={() => void runChecks()}>
      {loading ? "Analyzing evidence…" : assessment ? "Refresh report" : "Generate CrediMate report"}
    </button>
    {error && <p role="alert">Could not load the assessment. Try again.</p>}
    {assessment && <div aria-live="polite">
      {assessment.credimate_report && <ReportSummary report={assessment.credimate_report} />}
      <p><strong>{assessment.result}</strong></p>
      <dl>
        {assessment.checks.map(check => <Fragment key={check.name}>
          <dt>{check.name} · {check.status}</dt>
          <dd>{check.reason}</dd>
        </Fragment>)}
      </dl>
      {assessment.fired_rules && <div><strong>Fired rules</strong><ul>{assessment.fired_rules.map(rule => <li key={rule.id}><strong>{rule.id} · {rule.title}</strong><br />{rule.explanation}</li>)}</ul></div>}
      {assessment.missing_information?.length ? <div><strong>Missing or unverified information</strong><ul>{assessment.missing_information.map(item => <li key={item.type}>{item.items.join(", ")}</li>)}</ul></div> : null}
      <section className="assessment-risk-panel" aria-label="Illustrative Bayesian analysis">
        <h4>Illustrative Bayesian analysis</h4>
        {!assessment.bayesian_risk && <p className="assessment-pending">Estimate paused. A probability would be misleading until mandatory proofs and income evidence are accepted and the income policy is configured. Uploaded links count toward submission, while staff verification is a separate step.</p>}
        {assessment.bayesian_risk && <>
        <p>Estimated synthetic high-risk probability: <strong>{(assessment.bayesian_risk.risk_probability * 100).toFixed(1)}%</strong> · lower-risk probability: {(assessment.bayesian_risk.lower_risk_probability * 100).toFixed(1)}%</p>
        <p>{assessment.bayesian_risk.uncertain ? "Uncertain — manual review required." : "Synthetic estimate only; human review is required."} Evidence coverage: {(assessment.bayesian_risk.evidence_coverage * 100).toFixed(0)}%.</p>
        <p>{assessment.bayesian_risk.interpretation} Model uses {assessment.bayesian_risk.training_case_count} generated training cases and Laplace-smoothed conditional likelihoods.</p>
        {assessment.bayesian_risk.evidence_used.length > 0 && <><strong>Evidence and likelihoods by class</strong><ul>{assessment.bayesian_risk.evidence_used.map(item => <li key={item.feature}>{item.feature}: {item.observed_value} · high {((item.likelihood_by_class.high ?? 0) * 100).toFixed(1)}% · lower {((item.likelihood_by_class.lower ?? 0) * 100).toFixed(1)}%</li>)}</ul></>}
        {assessment.bayesian_risk.missing_evidence.length > 0 && <p>Unobserved: {assessment.bayesian_risk.missing_evidence.join(", ")}</p>}
        </>}
      </section>
      <p>Rule set {assessment.rule_set_version}</p>
      {assessment.created_at && <p>Assessed by {assessment.assessed_by_name} · {new Date(assessment.created_at).toLocaleString("en-IN")}</p>}
    </div>}
    <form className="what-if-form" onSubmit={runWhatIf}>
      <label>Scenario monthly income (₹)<input type="number" min="0" max="100000000" step="1000" value={whatIfIncome} onChange={event => setWhatIfIncome(event.target.value)} /></label>
      <label>Scenario EMI burden<select value={whatIfEmi} onChange={event => setWhatIfEmi(event.target.value)}><option value="">Use recorded / unknown</option><option value="low">Low</option><option value="moderate">Moderate</option><option value="high">High</option></select></label>
      <label>Scenario credit history<select value={whatIfCredit} onChange={event => setWhatIfCredit(event.target.value)}><option value="">Unknown</option><option value="good">Good</option><option value="thin">Limited history</option><option value="adverse">Adverse</option></select></label>
      <label>Scenario bank cashflow<select value={whatIfCashflow} onChange={event => setWhatIfCashflow(event.target.value)}><option value="">Unknown</option><option value="positive">Positive</option><option value="variable">Variable</option><option value="negative">Negative</option></select></label>
      <button className="documents-toggle" type="submit">Run what-if (not saved)</button>
    </form>
    {whatIfResult && <div className="what-if-result" aria-live="polite"><strong>What-if result (not saved)</strong>
      <p>Current: {whatIfResult.baseline.result} → Scenario: {whatIfResult.scenario.result}</p>
      {whatIfResult.scenario.fired_rules?.map(rule => <p key={rule.id}><strong>{rule.id}:</strong> {rule.explanation}</p>)}
      {whatIfResult.scenario.bayesian_risk && <p>Bayesian synthetic estimate: {(whatIfResult.baseline.bayesian_risk!.risk_probability * 100).toFixed(1)}% → {(whatIfResult.scenario.bayesian_risk.risk_probability * 100).toFixed(1)}% high-risk probability. Scenario is not saved and does not determine lending.</p>}
    </div>}
    <button className="documents-toggle" type="button" onClick={() => void loadHistory()}>{showHistory ? "Hide assessment history" : "View assessment history"}</button>
    {showHistory && <ol className="assessment-history">{history.map((item, index) => <li key={item.id ?? `${item.created_at}-${index}`}>
      {item.result} · {item.rule_set_version} · {item.assessed_by_name ?? "Staff"} · {item.created_at ? new Date(item.created_at).toLocaleString("en-IN") : "Just now"}
      {item.credimate_report && <details><summary>View saved CrediMate report</summary><ReportSummary report={item.credimate_report} /></details>}
    </li>)}</ol>}
  </details>;
}
