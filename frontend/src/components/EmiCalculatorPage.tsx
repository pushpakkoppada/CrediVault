import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Calculator, Info } from "lucide-react";
import { calculateEmi, type EmiCalculation } from "../content/emi";
import { PublicHeader } from "./Home";
import { FeatureIllustration } from "./FeatureIllustration";

const rupees = new Intl.NumberFormat("en-IN", {
  style: "currency", currency: "INR", minimumFractionDigits: 2, maximumFractionDigits: 2,
});

type TenureUnit = "months" | "years";

export function EmiCalculatorPage() {
  const [amount, setAmount] = useState("");
  const [annualRate, setAnnualRate] = useState("");
  const [tenure, setTenure] = useState("");
  const [unit, setUnit] = useState<TenureUnit>("months");
  const [calculation, setCalculation] = useState<EmiCalculation | null>(null);
  const [error, setError] = useState("");

  function clearResult() {
    setCalculation(null);
    setError("");
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const principal = Number(amount);
    const rate = Number(annualRate);
    const period = Number(tenure);
    const months = unit === "years" ? period * 12 : period;

    if (!amount || !annualRate || !tenure || !Number.isFinite(principal) || !Number.isFinite(rate)
      || !Number.isFinite(period) || principal <= 0 || rate < 0 || !Number.isInteger(months)
      || months <= 0 || months > 600) {
      setCalculation(null);
      setError("Enter a positive loan amount, a non-negative annual rate and a valid tenure up to 600 months.");
      return;
    }

    const result = calculateEmi(principal, rate, months);
    if (!result) {
      setCalculation(null);
      setError("These values are outside the calculator’s supported range. Check the amount, rate and tenure.");
      return;
    }
    setError("");
    setCalculation(result);
  }

  return <div className="public-site">
    <PublicHeader />
    <main className="emi-page">
      <div className="emi-page-inner">
        <nav className="loan-breadcrumb" aria-label="Breadcrumb"><Link to="/">Home</Link><span aria-hidden="true">/</span><span aria-current="page">EMI Calculator</span></nav>
        <section className="emi-page-heading">
          <span className="public-eyebrow">Informational tool</span>
          <h1>Estimate your monthly EMI</h1>
          <p>Enter a loan amount, the annual rate offered by your provider and a repayment tenure to estimate monthly payments.</p>
        </section>

        <div className="emi-page-grid">
          <form className="emi-input-card" onSubmit={handleSubmit}>
            <div className="loan-emi-heading"><FeatureIllustration symbol={Calculator} tone="teal" size="compact" /><div>
              <span className="public-eyebrow">Loan details</span><h2>Enter your estimate inputs</h2>
            </div></div>
            <label>Principal loan amount (₹)<input type="number" inputMode="decimal" min="0.01" step="0.01" required
              value={amount} onChange={event => { setAmount(event.target.value); clearResult(); }} placeholder="Example: 500000" /></label>
            <label>Annual interest rate (%)<input type="number" inputMode="decimal" min="0" max="100" step="0.01" required
              value={annualRate} onChange={event => { setAnnualRate(event.target.value); clearResult(); }} placeholder="Enter the provider’s rate" /></label>
            <div className="emi-tenure-row">
              <label>Loan tenure<input type="number" min="1" max={unit === "years" ? "50" : "600"} step="1" required
                value={tenure} onChange={event => { setTenure(event.target.value); clearResult(); }} placeholder={unit === "years" ? "Example: 5" : "Example: 60"} /></label>
              <label>Unit<select value={unit} onChange={event => { setUnit(event.target.value as TenureUnit); setTenure(""); clearResult(); }}>
                <option value="months">Months</option><option value="years">Years</option>
              </select></label>
            </div>
            {error && <p className="emi-error" role="alert">{error}</p>}
            <button className="hero-primary emi-calculate-button" type="submit">Calculate EMI <ArrowRight size={17} /></button>
            <p className="emi-formula-note">Tenure is converted to months for the calculation. The estimate assumes equal monthly payments.</p>
          </form>

          <section className={calculation ? "emi-output-card has-result" : "emi-output-card"} aria-labelledby="emi-results-title" aria-live="polite">
            <span className="public-eyebrow">Your estimate</span><h2 id="emi-results-title">Monthly repayment summary</h2>
            {calculation ? <>
              <div className="emi-monthly-result"><span>Estimated monthly EMI</span><strong>{rupees.format(calculation.monthlyPayment)}</strong></div>
              <dl className="emi-result-list">
                <div><dt>Total repayment</dt><dd>{rupees.format(calculation.totalRepayment)}</dd></div>
                <div><dt>Total interest</dt><dd>{rupees.format(calculation.totalInterest)}</dd></div>
              </dl>
              <p className="emi-result-term">Based on a principal of {rupees.format(Number(amount))} over {unit === "years" ? `${tenure} years` : `${tenure} months`}.</p>
            </> : <div className="emi-empty-result"><FeatureIllustration symbol={Calculator} /><p>Your EMI, total repayment and interest estimate will appear here.</p></div>}
          </section>
        </div>

        <aside className="emi-disclaimer"><Info size={18} /><p><strong>For information only.</strong> This calculator does not assess eligibility, create an application or guarantee approval. It excludes fees and charges. Actual payment amounts depend on the lender’s final rate, terms and calculation method.</p></aside>
        <section className="emi-formula-section"><div><span className="public-eyebrow">How the estimate is calculated</span><h2>Monthly EMI formula</h2><p>The calculation uses principal, monthly interest rate and the number of monthly payments.</p></div>
          <div className="emi-formula"><span>EMI = P × r × (1 + r)<sup>n</sup> / ((1 + r)<sup>n</sup> − 1)</span><small>For a zero interest rate, EMI = principal ÷ number of months.</small></div>
        </section>
        <div className="emi-bottom-link"><Link className="inline-link" to="/">Return to CrediVault home <ArrowRight size={16} /></Link></div>
      </div>
    </main>
    <footer className="public-footer"><div className="public-section-inner public-footer-inner">
      <Link to="/" aria-label="CrediVault home"><img src="./brand/credivault-horizontal.png" alt="CrediVault" /></Link>
      <p>© Smart Loan Eligibility Expert System</p>
      <Link to="/login">Applicant portal</Link>
    </div></footer>
  </div>;
}
