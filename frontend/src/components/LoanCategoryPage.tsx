import { Link, Navigate, useParams } from "react-router-dom";
import { ArrowLeft, ArrowRight, CheckCircle2, FileCheck2, ShieldCheck } from "lucide-react";
import { loanCategories } from "../content/loans";
import { LoanEmiEstimate } from "./LoanEmiEstimate";
import { PublicHeader, loanTones, loanTypes } from "./Home";
import { FeatureIllustration } from "./FeatureIllustration";

function DetailList({ items }: { items: string[] }) {
  return <ul className="loan-detail-list">{items.map(item => <li key={item}><CheckCircle2 size={17} /><span>{item}</span></li>)}</ul>;
}

export function LoanCategoryPage() {
  const { slug } = useParams();
  const category = loanCategories.find(item => item.slug === slug);
  if (!category) return <Navigate to="/" replace />;
  const related = loanCategories.filter(item => item.slug !== category.slug).slice(0, 3);
  const illustrationIndex = loanTypes.findIndex(item => item.title.toLowerCase() === slug);

  return <div className="public-site">
    <PublicHeader />
    <main className="loan-category-main">
      <div className="loan-category-wrap">
        <nav className="loan-breadcrumb" aria-label="Breadcrumb">
          <Link to="/">Home</Link><span aria-hidden="true">/</span><Link to="/" state={{ scrollTarget: "loans" }}>Loans</Link><span aria-hidden="true">/</span><span aria-current="page">{category.title}</span>
        </nav>

        <section className="loan-detail-hero">
          <div><span className="public-eyebrow">Loan category</span><h1>{category.title}</h1>
            <p className="loan-detail-intro">{category.overview}</p>
            <div className="loan-detail-actions"><Link to="/login" className="hero-primary">Continue to applicant portal <ArrowRight size={17} /></Link>
              <Link to="/" state={{ scrollTarget: "loans" }} className="loan-back-link"><ArrowLeft size={16} /> All loan categories</Link></div>
          </div>
          <aside className="loan-purpose-card"><FeatureIllustration symbol={loanTypes[illustrationIndex]?.icon ?? FileCheck2} tone={loanTones[illustrationIndex]} size="feature" artwork={category.slug} /><div><h2>Purpose</h2><p>{category.purpose}</p></div></aside>
        </section>

        <nav className="loan-guide-nav" aria-label="On this page">
          {[["eligibility", "Eligibility"], ["documents", "Documents"], ["review", "Verification"], ["estimate", "EMI estimate"]].map(([id, label]) =>
            <button key={id} type="button" onClick={() => {
              const section = document.getElementById(`loan-guide-${id}`);
              section?.focus({ preventScroll: true });
              section?.scrollIntoView({ block: "start" });
            }}>{label}</button>)}
        </nav>

        <section className="loan-detail-section" id="loan-guide-eligibility" tabIndex={-1} aria-labelledby="loan-eligibility-title">
          <div className="loan-detail-heading"><span className="public-eyebrow">Before applying</span><h2 id="loan-eligibility-title">Eligibility information</h2><p>These are general assessment topics for this category. Actual criteria depend on the applicable provider and the verified application.</p></div>
          <DetailList items={category.eligibility} />
        </section>

        <section className="loan-detail-section documents-section" id="loan-guide-documents" tabIndex={-1} aria-labelledby="loan-documents-title">
          <div className="loan-detail-heading"><span className="public-eyebrow">Supporting evidence</span><h2 id="loan-documents-title">Documents that may be requested</h2><p>Examples only. The documents needed depend on the applicant, purpose and review requirements.</p></div>
          <DetailList items={category.documents} />
        </section>

        <section className="loan-review-grid" id="loan-guide-review" tabIndex={-1}>
          <article><FeatureIllustration symbol={FileCheck2} /><h2>Income and work details</h2><p>{category.incomeDetails}</p></article>
          <article><FeatureIllustration symbol={ShieldCheck} tone="teal" /><h2>Verification</h2><p>{category.verification}</p></article>
        </section>

        <section className="loan-rate-note">
          <div><span className="public-eyebrow">Interest and charges</span><h2>Check the terms that apply to you</h2><p>CrediVault does not set or promise lender interest rates. No verified rate is configured for this category. Ask the applicable provider for its current rate, fees and repayment terms.</p></div>
          <p className="loan-rate-badge">No rate preselected</p>
        </section>

        <div id="loan-guide-estimate" tabIndex={-1}><LoanEmiEstimate /></div>
        <p className="loan-full-calculator"><Link className="inline-link" to="/emi-calculator">Open the full EMI calculator <ArrowRight size={16} /></Link></p>

        <section className="loan-final-cta"><div><span className="public-eyebrow">Continue when ready</span><h2>Start with the applicant portal</h2><p>The portal lets applicants sign in or create an applicant account.</p></div><Link to="/login" className="hero-primary">Open applicant portal <ArrowRight size={17} /></Link></section>

        <section className="related-loans" aria-labelledby="related-loans-title"><h2 id="related-loans-title">Explore other loan categories</h2>
          <div>{related.map(item => <Link key={item.slug} to={`/loans/${item.slug}`}><span><strong>{item.title}</strong><small>{item.shortDescription}</small></span><ArrowRight size={17} /></Link>)}</div>
        </section>
      </div>
    </main>
    <footer className="public-footer"><div className="public-section-inner public-footer-inner">
      <Link to="/" aria-label="CrediVault home"><img src="./brand/credivault-horizontal.png" alt="CrediVault" /></Link>
      <p>© Smart Loan Eligibility Expert System</p>
      <Link to="/login">Applicant portal</Link>
    </div></footer>
  </div>;
}
