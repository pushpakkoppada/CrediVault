import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, CircleHelp, Search } from "lucide-react";
import { faqCategories, faqEntries, type FaqCategory } from "../content/faqs";
import { PublicHeader } from "./Home";
import { FeatureIllustration } from "./FeatureIllustration";

export function FaqPage() {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState<FaqCategory | "All">("All");
  const visibleFaqs = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    return faqEntries.filter(item => (category === "All" || item.category === category)
      && (!normalized || `${item.question} ${item.answer} ${item.category}`.toLowerCase().includes(normalized)));
  }, [category, query]);

  return <div className="public-site">
    <PublicHeader />
    <main className="faq-page">
      <div className="faq-page-inner">
        <nav className="loan-breadcrumb" aria-label="Breadcrumb"><Link to="/">Home</Link><span aria-hidden="true">/</span><span aria-current="page">FAQs</span></nav>
        <header className="faq-page-heading">
          <FeatureIllustration symbol={CircleHelp} tone="teal" />
          <span className="public-eyebrow">Help and information</span>
          <h1>Frequently asked questions</h1>
          <p>Find answers about applications, eligibility review, EMI estimates and system status.</p>
        </header>
        <div className="faq-search-wrap"><Search size={19} aria-hidden="true" /><input type="search" value={query}
          onChange={event => setQuery(event.target.value)} placeholder="Search questions and answers"
          aria-label="Search FAQs" /></div>
        <div className="faq-filters" role="group" aria-label="Filter by topic">
          <button type="button" className={category === "All" ? "is-active" : ""} aria-pressed={category === "All"} onClick={() => setCategory("All")}>All topics</button>
          {faqCategories.map(item => <button type="button" key={item} className={category === item ? "is-active" : ""}
            aria-pressed={category === item} onClick={() => setCategory(item)}>{item}</button>)}
        </div>
        <section className="faq-page-list" aria-label="Frequently asked questions" aria-live="polite">
          {visibleFaqs.length ? visibleFaqs.map((item, index) => <details key={item.question} open={index === 0 && query.length > 0}>
            <summary><span>{item.question}</span><small>{item.category}</small></summary><p>{item.answer}</p>
          </details>) : <p className="faq-no-results">No matching answers. Try a different search or topic.</p>}
        </section>
        <section className="faq-help-card"><div><span className="public-eyebrow">Continue exploring</span><h2>Ready to estimate a monthly payment?</h2><p>Use your provider’s annual rate to calculate an informational EMI estimate.</p></div>
          <Link to="/emi-calculator" className="hero-primary">Open EMI Calculator <ArrowRight size={17} /></Link></section>
      </div>
    </main>
    <footer className="public-footer"><div className="public-section-inner public-footer-inner">
      <Link to="/" aria-label="CrediVault home"><img src="./brand/credivault-horizontal.png" alt="CrediVault" /></Link>
      <p>© Smart Loan Eligibility Expert System</p>
      <Link to="/login">Applicant portal</Link>
    </div></footer>
  </div>;
}
