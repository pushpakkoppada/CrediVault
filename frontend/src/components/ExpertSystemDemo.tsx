import { useEffect, useState } from "react";
import axios from "axios";
import { PublicHeader } from "./Home";

type DemoResult = {
  result: string;
  fired_rules: { id: string; title: string; explanation: string }[];
  bayesian_risk: { risk_probability: number; evidence_coverage: number; training_case_count: number };
  benchmark: {
    instances: number;
    split: { train_instances: number; test_instances: number };
    metrics: { accuracy: number; f1_positive_class_plus: number };
  };
};

const percent = (value: number) => `${(value * 100).toFixed(2)}%`;

export function ExpertSystemDemo() {
  const [accepted, setAccepted] = useState(false);
  const [result, setResult] = useState<DemoResult | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    axios.get<DemoResult>("/api/v1/expert-demo", {
      params: { proof_accepted: accepted }, signal: controller.signal, timeout: 10000,
    }).then(({ data }) => { if (!controller.signal.aborted) setResult(data); })
      .catch(() => { if (!controller.signal.aborted) setError(true); });
    return () => controller.abort();
  }, [accepted]);

  function selectProof(value: boolean) {
    setResult(null);
    setError(false);
    setAccepted(value);
  }

  return <div className="public-site">
    <PublicHeader />
    <main className="page-width workspace-main">
      <h1>Live expert system demo</h1>
      <p className="workspace-intro">Change the evidence on a fictional ₹2.5 lakh education loan to see the rules and Bayesian estimate run on the server.</p>
      <nav className="applicant-nav" aria-label="Sample evidence">
        <button type="button" aria-pressed={!accepted} onClick={() => selectProof(false)} disabled={!accepted}>Admission letter missing</button>
        <button type="button" aria-pressed={accepted} onClick={() => selectProof(true)} disabled={accepted}>Admission letter accepted</button>
      </nav>
      {error ? <p role="alert">The demo could not load. Refresh or choose the other evidence option to retry.</p> :
        !result ? <p role="status">Running the assessment…</p> :
        <section className="application-list-section" aria-label="Live assessment results">
          <div className="application-list">
            <article className="application-card">
              <h2>IF–THEN rules</h2>
              <p><strong>{result.result}</strong></p>
              <ul>{result.fired_rules.map(rule => <li key={rule.id}>
                <strong>{rule.id} · {rule.title}</strong><p>{rule.explanation}</p>
              </li>)}</ul>
            </article>
            <article className="application-card">
              <h2>Bayesian estimate</h2>
              <p><strong>{percent(result.bayesian_risk.risk_probability)}</strong> illustrative high-risk probability.</p>
              <p>Evidence coverage {percent(result.bayesian_risk.evidence_coverage)}. The model uses {result.bayesian_risk.training_case_count} synthetic training cases.</p>
            </article>
            <article className="application-card">
              <h2>UCI Credit Approval benchmark</h2>
              <p>Separate academic experiment using {result.benchmark.instances} records, with {result.benchmark.split.train_instances} for training and {result.benchmark.split.test_instances} for testing.</p>
              <p><strong>{percent(result.benchmark.metrics.accuracy)}</strong> accuracy · <strong>{percent(result.benchmark.metrics.f1_positive_class_plus)}</strong> F1</p>
              <a className="inline-link" href="https://archive.ics.uci.edu/dataset/27/credit+approval">View the official UCI dataset</a>
            </article>
          </div>
        </section>}
    </main>
  </div>;
}
