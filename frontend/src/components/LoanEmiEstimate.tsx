import { useState } from "react";
import { Calculator } from "lucide-react";
import { calculateEmi } from "../content/emi";
import { FeatureIllustration } from "./FeatureIllustration";

const rupees = new Intl.NumberFormat("en-IN", {
  style: "currency", currency: "INR", maximumFractionDigits: 0,
});

export function LoanEmiEstimate() {
  const [amount, setAmount] = useState("");
  const [annualRate, setAnnualRate] = useState("");
  const [months, setMonths] = useState("");
  const principal = Number(amount);
  const yearlyRate = Number(annualRate);
  const duration = Number(months);
  const ready = amount !== "" && annualRate !== "" && months !== ""
    && principal > 0 && yearlyRate >= 0 && duration > 0
    && Number.isFinite(principal) && Number.isFinite(yearlyRate) && Number.isFinite(duration);
  const calculation = ready ? calculateEmi(principal, yearlyRate, duration) : null;

  return <section className="loan-emi-card" aria-labelledby="loan-emi-title">
    <div className="loan-emi-heading"><FeatureIllustration symbol={Calculator} tone="teal" size="compact" /><div>
      <span className="public-eyebrow">Informational estimate</span>
      <h2 id="loan-emi-title">Estimate a monthly EMI</h2>
    </div></div>
    <div className="loan-emi-fields">
      <label>Loan amount (₹)<input inputMode="numeric" type="number" min="1" max="100000000" step="1000"
        value={amount} onChange={event => setAmount(event.target.value)} placeholder="Example: 500000" /></label>
      <label>Annual interest rate (%)<input inputMode="decimal" type="number" min="0" max="60" step="0.1"
        value={annualRate} onChange={event => setAnnualRate(event.target.value)} placeholder="Enter a rate to estimate" /></label>
      <label>Tenure (months)<input inputMode="numeric" type="number" min="1" max="600" step="1"
        value={months} onChange={event => setMonths(event.target.value)} placeholder="Example: 36" /></label>
    </div>
    <div className={ready ? "loan-emi-result is-ready" : "loan-emi-result"} aria-live="polite">
      {calculation ? <>
        <div><span>Estimated monthly EMI</span><strong>{rupees.format(calculation.monthlyPayment)}</strong></div>
        <p>Estimated total interest <strong>{rupees.format(calculation.totalInterest)}</strong></p>
      </> : <p>Enter an amount, annual rate and tenure to see an estimate.</p>}
    </div>
    <p className="loan-emi-note">Illustrative only. This estimate excludes fees and may differ from a lender’s final terms. No interest rate is preselected.</p>
  </section>;
}
