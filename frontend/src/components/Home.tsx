import { useEffect, useState, type MouseEvent } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { ServiceComparison } from "./ServiceComparison";
import { FeatureIllustration } from "./FeatureIllustration";
import {
  ArrowRight, BadgeCheck, BriefcaseBusiness, Building2, CarFront, ChartNoAxesCombined, CheckCircle2,
  Calculator, ChevronRight, FileCheck2, GraduationCap, HeartPulse, House, ImagePlus, Wheat,
  ListChecks, LockKeyhole, MapPin, Menu, ShieldCheck, Sparkles, UserRoundCheck, WalletCards, X, type LucideIcon,
} from "lucide-react";

const navigation = [
  ["Services", "services"], ["CrediMate", "assistant"], ["Loans", "loans"], ["How It Works", "how-it-works"],
  ["Security", "security"],
] as const;

export const loanTypes: { title: string; description: string; icon: LucideIcon }[] = [
  { title: "Personal", description: "For planned personal expenses.", icon: WalletCards },
  { title: "Home", description: "For housing and home needs.", icon: House },
  { title: "Education", description: "For education and study costs.", icon: GraduationCap },
  { title: "Vehicle", description: "For a vehicle purchase.", icon: CarFront },
  { title: "Business", description: "For commercial and business needs.", icon: BriefcaseBusiness },
  { title: "Agriculture", description: "For agriculture related needs.", icon: Wheat },
  { title: "Medical", description: "For medical expenses.", icon: HeartPulse },
];

export const loanTones = ["blue", "teal", "violet", "blue", "amber", "teal", "rose"] as const;

const services: { title: string; description: string; icon: LucideIcon }[] = [
  { title: "Loan applications and tracking", description: "Create an applicant account, submit a request in one of seven categories, and follow updates in Application history.", icon: WalletCards },
  { title: "Document checklist and verification", description: "See proofs based on the application purpose, upload files, and follow review or replacement requests by version.", icon: FileCheck2 },
  { title: "Eligibility and uncertainty analysis", description: "Review the IF–THEN rules that fired, the evidence gaps, and an illustrative Bayesian estimate of uncertainty.", icon: ListChecks },
  { title: "Staff review workspace", description: "Authorized staff can take cases, update review status, record document checks, and review saved assessments. Administrators can configure policy values and proof requirements.", icon: UserRoundCheck },
  { title: "CrediMate guidance and reporting", description: "Ask questions, identify a document image on your device, check your own application status, or generate a report as authorized staff.", icon: Sparkles },
  { title: "EMI estimates and loan guides", description: "Explore loan categories and estimate monthly payments using an amount, interest rate, and tenure you enter.", icon: Calculator },
];

const demoSupport = [
  { name: "CrediVault Loan", email: "support@loan.credivault.example", mobile: "+91 00000 00001" },
  { name: "CrediVault Services", email: "support@services.credivault.example", mobile: "+91 00000 00002" },
];

export function PublicHeader() {
  const [open, setOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  function scrollToSection(id: string) {
    setOpen(false);
    if (location.pathname === "/") {
      document.getElementById(id)?.scrollIntoView({ behavior: window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches ? "auto" : "smooth", block: "start" });
    } else {
      navigate("/", { state: { scrollTarget: id } });
    }
  }
  return <header className="public-header">
    <div className="public-header-inner">
      <Link className="public-brand" to="/" aria-label="CrediVault home">
        <img className="public-brand-original" src="./brand/credivault-horizontal.png" alt="CrediVault — Smart Lending. Secure Decisions." />
      </Link>
      <button className="public-menu-toggle" aria-label={open ? "Close navigation" : "Open navigation"}
        aria-expanded={open} aria-controls="public-navigation" onClick={() => setOpen(!open)}>
        {open ? <X size={21} /> : <Menu size={21} />}
      </button>
      <nav id="public-navigation" className={open ? "public-navigation is-open" : "public-navigation"}
        aria-label="Main navigation">
        {navigation.map(([label, target]) => <a key={label} href={`/#${target}`}
          onClick={event => { event.preventDefault(); scrollToSection(target); }}>{label}</a>)}
        <Link to="/emi-calculator" onClick={() => setOpen(false)}>EMI Calculator</Link>
        <Link to="/faqs" onClick={() => setOpen(false)}>FAQs</Link>
        <a href="/#contact" onClick={event => { event.preventDefault(); scrollToSection("contact"); }}>Contact</a>
        <Link className="public-get-started" to="/login" onClick={() => setOpen(false)}>
          Applicant Portal <ChevronRight size={16} />
        </Link>
      </nav>
    </div>
  </header>;
}

function SectionHeading({ eyebrow, title, description }: { eyebrow: string; title: string; description: string }) {
  return <div className="public-section-heading">
    <span className="public-eyebrow">{eyebrow}</span>
    <h2>{title}</h2>
    <p>{description}</p>
  </div>;
}

export function Home({ onAskCrediMate }: { onAskCrediMate: () => void }) {
  const location = useLocation();
  const navigate = useNavigate();
  useEffect(() => {
    const state = location.state as { scrollTarget?: string } | null;
    if (!state?.scrollTarget) return;
    requestAnimationFrame(() => {
      document.getElementById(state.scrollTarget!)?.scrollIntoView({ behavior: window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches ? "auto" : "smooth", block: "start" });
      navigate("/", { replace: true, state: null });
    });
  }, [location.key, location.state, navigate]);

  function sectionLink(event: MouseEvent<HTMLAnchorElement>, id: string) {
    event.preventDefault();
    document.getElementById(id)?.scrollIntoView({ behavior: window.matchMedia?.("(prefers-reduced-motion: reduce)")?.matches ? "auto" : "smooth", block: "start" });
  }

  return <div className="public-site">
    <PublicHeader />
    <main id="page-content">
      <section className="home-hero">
        <div className="home-hero-inner">
          <div className="home-hero-copy">
            <h1>Understand how a loan application is <em>reviewed.</em></h1>
            <p className="hero-description">CrediVault connects applicant documents, rule-based eligibility checks, and human review. CrediMate helps applicants navigate the process and gives authorized staff a report on the evidence.</p>
            <div className="hero-actions">
              <Link className="hero-primary" to="/login">Open CrediVault Loan <ArrowRight size={18} /></Link>
              <a className="hero-secondary" href="#how-it-works" onClick={event => sectionLink(event, "how-it-works")}>See how it works</a>
            </div>
            <p className="hero-note"><ShieldCheck size={16} /> Recommendations support review. Authorized administrators make final decisions.</p>
          </div>
          <div className="hero-visual" aria-label="CrediVault logo and secure lending illustration">
            <div className="hero-logo-card">
              <img src="./brand/credivault-stacked.png" alt="CrediVault shield, bank and vault logo" />
              <div className="hero-verify-card"><FeatureIllustration symbol={BadgeCheck} tone="teal" size="compact" /><div><strong>Evidence-led review</strong><small>Clear steps from application to decision</small></div></div>
            </div>
          </div>
        </div>
      </section>

      <section className="public-section services-section" id="services">
        <div className="public-section-inner">
          <SectionHeading eyebrow="CrediVault services" title="What you can do today" description="Use CrediVault Loan to apply and track an application. CrediVault’s review tools help staff explain the evidence and record their next steps." />
          <div className="services-grid">
            {services.map(({ title, description, icon: Icon }, index) => <article className="service-card" key={title}>
              <FeatureIllustration symbol={Icon} workflowIcon={[7, 1, 8, 9, 10, 11][index]} tone="teal" /><h3>{title}</h3><p>{description}</p>
            </article>)}
          </div>
          <aside className="field-inspection-info" aria-labelledby="field-inspection-title">
            <FeatureIllustration symbol={MapPin} homeIcon={3} tone="teal" />
            <div><h3 id="field-inspection-title">Field support and physical inspections</h3>
              <p>A district officer can assign an application to a field officer in the applicant’s area. The field officer uploads evidence and records findings for the review team.</p></div>
          </aside>
        </div>
      </section>

      <section className="public-section about-section" id="about">
        <div className="public-section-inner about-grid">
          <SectionHeading eyebrow="What we built" title="An explainable loan eligibility system" description="The CrediVault academic prototype turns recorded application evidence into review recommendations that staff can inspect." />
          <div className="about-copy">
            <p>Applicants submit details and a purpose-specific set of proofs. The rule engine shows which checks fired and which facts need verification.</p>
            <p>A Bayesian estimate illustrates uncertainty using synthetic data. Staff can review the recorded evidence and make the final decision.</p>
          </div>
        </div>
      </section>

      <section className="public-section assistant-section" id="assistant">
        <div className="public-section-inner assistant-overview">
          <div className="assistant-intro-card">
            <img src="./brand/credimate-robot.png" alt="" width="140" height="140" loading="lazy" />
            <SectionHeading eyebrow="CrediMate" title="Get help at each step" description="Ask about loan categories, document requirements, application status, or eligibility checks." />
            <button className="hero-primary" type="button" onClick={onAskCrediMate}><Sparkles size={17} /> Ask CrediMate</button>
          </div>
          <div className="assistant-capabilities">
            <article><FeatureIllustration symbol={ListChecks} homeIcon={0} tone="blue" /><div><h3>Application guidance</h3><p>Get help with the application checklist. Signed-in applicants can check their own application status.</p></div></article>
            <article><FeatureIllustration symbol={ImagePlus} homeIcon={1} tone="teal" /><div><h3>Document image identification</h3><p>Identify likely document types such as PAN or Aadhaar. The browser reads the image locally.</p></div></article>
            <article><FeatureIllustration symbol={FileCheck2} homeIcon={2} tone="violet" /><div><h3>Reports for authorized staff</h3><p>Summarize submitted facts, fired rules, evidence gaps, and suggested verification steps for an accessible case.</p></div></article>
          </div>
        </div>
      </section>

      <section className="public-section loan-section" id="loans">
        <div className="public-section-inner">
          <SectionHeading eyebrow="Loan categories" title="Explore the support you need" description="Choose a category to begin understanding the application journey. Rates and lender terms depend on the applicable provider and are not set here." />
          <div className="loan-grid">
            {loanTypes.map(({ title, description, icon: Icon }, index) => <Link className="loan-card loan-card-link" key={title} to={`/loans/${title.toLowerCase()}`} aria-label={`Read about ${title.toLowerCase()} loans`}>
              <FeatureIllustration symbol={Icon} tone={loanTones[index]} artwork={title.toLowerCase()} />
              <h3>{title} Loan</h3><p>{description}</p>
              <span className="loan-card-cta">Explore <ArrowRight size={15} /></span>
            </Link>)}
          </div>
        </div>
      </section>

      <section className="public-section steps-section" id="how-it-works">
        <div className="public-section-inner">
          <SectionHeading eyebrow="How it works" title="A guided application and review" description="The process keeps each stage visible, from the first details to a human decision." />
          <div className="steps-grid">
            <article className="step-card"><FeatureIllustration symbol={FileCheck2} workflowIcon={0} /><h3>Share your application</h3><p>Select a loan category and provide the information and documents requested for review.</p></article>
            <article className="step-card"><FeatureIllustration symbol={UserRoundCheck} workflowIcon={1} tone="teal" /><h3>Verify the evidence</h3><p>Authorized staff review submitted documents and can request replacements. District officers can assign field inspections when a case needs in-person verification.</p></article>
            <article className="step-card"><FeatureIllustration symbol={Building2} workflowIcon={2} tone="violet" /><h3>Receive a human decision</h3><p>An authorized administrator considers the evidence and the expert system’s explanation.</p></article>
          </div>
        </div>
      </section>

      <section className="public-section eligibility-section" id="eligibility">
        <div className="public-section-inner eligibility-grid">
          <div>
            <SectionHeading eyebrow="Eligibility information" title="Understand what may be reviewed" description="The information needed can vary by loan category and application." />
            <p className="eligibility-caveat">An eligibility estimate is informational. It is not a loan offer, approval or guarantee.</p>
            <Link className="inline-link" to="/login">Continue to the applicant portal <ArrowRight size={16} /></Link>
          </div>
          <div className="eligibility-list">
            {[["Income and work", "Income source, employment or business details."], ["Existing obligations", "Current loans and monthly financial commitments."], ["Supporting documents", "Records needed to verify identity and application details."], ["Credit information", "Processed with applicant consent and authorized access."]].map(([title, text]) => <div key={title}><CheckCircle2 size={19} /><p><strong>{title}</strong><span>{text}</span></p></div>)}
          </div>
        </div>
      </section>

      <section className="verification-band" id="security">
        <div className="public-section-inner verification-grid">
          <div><span className="public-eyebrow">Security and privacy</span><h2>How we protect applicant data</h2><p>Applicants consent to share their application details with authorized reviewers. The server checks access before anyone can see an application or download a document.</p></div>
          <div className="verification-points"><p><LockKeyhole size={20} /> Passwords are stored as salted hashes</p><p><ShieldCheck size={20} /> Private documents and role-based access</p><p><BadgeCheck size={20} /> Document versions and review history</p></div>
        </div>
      </section>

      <section className="public-section rules-section" id="expert-system" aria-label="How CrediVault evaluates evidence">
        <div className="public-section-inner rules-card">
          <FeatureIllustration symbol={CheckCircle2} homeIcon={4} tone="teal" />
          <div><span className="public-eyebrow">Explainable expert system</span><h2>See why an eligibility rule fired</h2><p>The engine starts with recorded facts and uses forward chaining to apply IF–THEN rules. Staff can see the rules that fired, the evidence behind them, and what still needs verification.</p></div>
          <span className="rules-mark" aria-hidden="true">IF <ChevronRight size={15} /> THEN</span>
        </div>
        <div className="public-section-inner bayesian-card">
          <FeatureIllustration symbol={ChartNoAxesCombined} homeIcon={5} tone="teal" />
          <div><span className="public-eyebrow">Bayesian reasoning</span><h2>Show uncertainty when evidence is incomplete</h2><p>CrediVault’s Naive Bayes model uses 240 synthetic cases to illustrate how recorded evidence changes a risk estimate. Staff can see which evidence was used, which facts are missing, and when the estimate is uncertain.</p>
            <p>Officers can compare what-if scenarios without saving changes to an application. The estimate supports human review.</p>
            <Link className="inline-link" to="/expert-demo">Try the live expert system demo <ArrowRight size={16} /></Link>
          </div>
        </div>
      </section>

      <ServiceComparison />

      <section className="public-section faq-section" id="faqs">
        <div className="public-section-inner faq-grid">
          <SectionHeading eyebrow="FAQs" title="A few things to know" description="Answers about the eligibility review process." />
          <div className="faq-list">
            <details><summary>Does an eligibility recommendation mean my loan is approved?</summary><p>No. It is decision support. An authorized administrator makes the final decision after reviewing the application and evidence.</p></details>
            <details><summary>How is credit information checked?</summary><p>Credit checks require applicant consent and authorized access. If a live authorized service is unavailable, the workflow can use a report provided by the applicant for manual review.</p></details>
            <details><summary>Are interest rates shown here official offers?</summary><p>No. Any future rates shown for illustration must be labelled clearly. Actual terms depend on the applicable lender.</p></details>
            <Link className="inline-link faq-more-link" to="/faqs">Browse all FAQs <ArrowRight size={16} /></Link>
          </div>
        </div>
      </section>

      <section className="public-section service-entry-section" aria-label="Get started with CrediVault">
        <div className="public-section-inner service-entry-grid">
          <article className="service-entry-card">
            <FeatureIllustration symbol={ShieldCheck} homeIcon={6} tone="teal" />
            <h2>Get CrediVault Services</h2><p>Explore the eligibility checks, document review, and CrediMate tools available in CrediVault.</p>
            <a className="hero-primary" href="#services" onClick={event => sectionLink(event, "services")}>Explore services <ArrowRight size={17} /></a>
          </article>
          <article className="service-entry-card service-entry-loan">
            <FeatureIllustration symbol={WalletCards} homeIcon={7} />
            <h2>Get CrediVault Loan</h2><p>Open the applicant portal to submit a loan request, upload supporting documents, and track your application.</p>
            <Link className="hero-primary" to="/login">Open CrediVault Loan <ArrowRight size={17} /></Link>
          </article>
        </div>
      </section>

      <section className="contact-band" id="contact">
        <div className="public-section-inner">
          <div className="contact-inner">
            <div><h2>Customer support</h2><p>Contact details are illustrative. For help using the site, ask CrediMate.</p></div>
            <div className="contact-actions"><button type="button" className="hero-secondary" onClick={onAskCrediMate}>Ask CrediMate</button><Link to="/login" className="hero-primary">Open applicant portal <ArrowRight size={18} /></Link></div>
          </div>
          <div className="contact-support-grid">
            {demoSupport.map(contact => <article className="contact-support-card" key={contact.name}>
              <h3>{contact.name}</h3>
              <dl><div><dt>Email</dt><dd>{contact.email}</dd></div><div><dt>Mobile</dt><dd>{contact.mobile}</dd></div></dl>
            </article>)}
          </div>
        </div>
      </section>
    </main>
    <footer className="public-footer"><div className="public-section-inner public-footer-inner">
      <p>© CrediVault · Smart Loan Eligibility Expert System</p>
      <Link to="/login">CrediVault Loan</Link>
    </div></footer>
  </div>;
}
