import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from "react";
import axios from "axios";
import { ArrowUp, ArrowUpRight, BookOpen, ClipboardList, FileCheck2, ImagePlus, Plus, Search, ShieldCheck, Sparkles, TrendingUp } from "lucide-react";
import { Link } from "react-router-dom";
import { loanCategories } from "../content/loans";
import { faqEntries } from "../content/faqs";
import { identifyDocumentImage } from "../content/documentIdentification";
import { Modal } from "./Modal";

const topics = [
  { label: "How do I apply?", match: /\b(apply|register|signup|sign up|application process)\b/i, answer: "Create an applicant account and sign in. Choose a loan category, enter the purpose and applicant details, review the document checklist, then submit the application from your workspace." },
  { label: "Which documents do I need?", match: /\b(documents?|proofs?|upload|checklist)\b/i, answer: "The application form previews a checklist for your loan category, purpose and circumstances. Open your submitted application to upload a file under each requested proof." },
  { label: "Check my application status", match: /\b(status|track|progress)\b/i, answer: "" },
  { label: "How do eligibility rules work?", match: /\b(eligib\w*|rules?|fired|recommend\w*|approve\w*|decision)\b/i, answer: "The expert system applies configured rules to recorded facts, such as income and document verification. A fired rule is one whose conditions matched. Staff can see the rule IDs and explanations in the assessment. An authorized human reviewer makes the decision." },
  { label: "What does estimated risk mean?", match: /\b(risk|bayes\w*|posterior|probability|uncertain\w*)\b/i, answer: "The Bayesian module updates an illustrative risk estimate using observed evidence and a synthetic training dataset. Omitted facts reduce evidence coverage. Staff should review uncertain results and check the evidence listed in the assessment." },
  { label: "What if more verification is needed?", match: /\b(verification|verify|replacement|rejected|information requested)\b/i, answer: "Check the application timeline and each proof's review status in your workspace. If a replacement is requested, upload it under the same proof type. An authorized reviewer checks the latest version." },
  { label: "Inspect loan and inspection", match: /\b(inspect|inspection|physical verification)\b/i, answer: "CrediVault's physical verification guidance is based on the requested loan amount. Below ₹2 lakh, no mandatory physical verification applies. From ₹2 lakh to below ₹10 lakh, simple verification applies. At ₹10 lakh and above, enhanced inspection applies. An authorized officer records the final verification." },
];

const replyLinks = {
  history: { to: "/workspace", state: { applicantPane: "history" }, label: "View my applications" },
  services: { to: "/", state: { scrollTarget: "services" }, label: "Explore CrediVault Services" },
  loan: { to: "/login", state: null, label: "Open CrediVault Loan" },
} as const;
type ReplyLink = keyof typeof replyLinks;

const siteGuidance: { match: RegExp; answer: string; link?: ReplyLink }[] = [
  { match: /^how (?:does|do) (?:this|it|credivault) work(?:s)?[?.!]*$/i, answer: "CrediVault guides you through choosing a loan category, submitting your application, and uploading supporting documents. You can follow progress in your applicant workspace. CrediMate explains the steps and eligibility checks, and authorized staff make the final decision.", link: "loan" },
  { match: /\b(?:credivault\s+)?services\b|\bwhat (?:does|can) credivault (?:offer|provide|do)\b/i, answer: "On the homepage, choose Get CrediVault Services, then Explore services. You can browse the loan guides and EMI calculator, get help from CrediMate, and learn how document verification and eligibility reviews work. To apply, upload documents, or track your own request, use CrediVault Loan.", link: "services" },
  { match: /\b(?:open|get|start|access)\b.*\bcredivault loan\b|^credivault loan(?: portal)?[?.!]?$/i, answer: "Open CrediVault Loan and choose Applicant. Sign in or create an account to apply, upload documents, and follow updates in Application history.", link: "loan" },
  { match: /\b(?:field support|(?:physical|in.person|field) (?:verification|inspections?|visits?))\b/i, answer: "District officers assign inspections. The assigned field officer uploads proof and records findings under Inspect application.", link: "services" },
  { match: /\b(reset|forgot|recover)\b.*\bpassword\b|\bforgotten password\b/i, answer: "At sign-in, choose Forgot your password? to request a code. Once an administrator verifies your account and gives you the code, choose I have a reset code." },
  { match: /\b(system status|database|postgres|sql unavailable)\b/i, answer: "Open System status from the sign-in page to check the API and database. Account and application actions require both services." },
  { match: /\b(emi|interest rate|monthly payment|tenure)\b/i, answer: "Open the EMI Calculator and enter a loan amount, an annual interest rate and a term in months or years. It estimates monthly EMI, total interest and total repayment using the rate you enter." },
  { match: /\b(cancel|withdraw)\b/i, answer: "Open your application in the applicant workspace and choose Cancel application before review is completed. A cancelled case closes further uploads." },
  { match: /\b(staff account|field officer|district officer|state officer|admin role|staff access)\b/i, answer: "An authorized administrator provisions staff accounts. Select Staff at sign-in. Staff can review cases in their queue according to their role and assignment." },
  { match: /\b(sign in|log in|login|account password)\b/i, answer: "Choose Applicant or Staff on the sign-in page and enter your registered email and account password. Applicants can select Sign up to create an account." },
  { match: /\b(loan types|loan categories|types of loans)\b/i, answer: `CrediVault has seven categories: ${loanCategories.map(loan => loan.title).join(", ")}. Open a category from the home page for purposes and document examples.` },
];

const searchWords = (text: string) => new Set(text.toLowerCase().match(/\b[a-z]{4,}\b/g) ?? []);
const catalog = faqEntries.map(faq => ({ ...faq, words: searchWords(faq.question) }));
type Turn = { question: string; answer: string; link?: ReplyLink; modelContext?: boolean };
const robotImage = "./brand/credimate-robot.png";
const topicIcons = [ClipboardList, FileCheck2, TrendingUp, BookOpen, Sparkles, ShieldCheck, Search];

const statusLabels: Record<string, string> = {
  submitted: "Submitted",
  in_review: "In review",
  information_requested: "More information requested",
  review_completed: "Review completed",
  approved: "Approved",
  on_courier: "On courier",
  on_inspection: "On inspection",
  cancelled: "Cancelled",
};

export function CrediMate({ dialog }: { dialog?: { open: boolean; onOpen: () => void; onClose: () => void } }) {
  const [localOpen, setLocalOpen] = useState(false);
  const open = dialog?.open ?? localOpen;
  const openDialog = dialog?.onOpen ?? (() => setLocalOpen(true));
  const closeDialog = dialog?.onClose ?? (() => setLocalOpen(false));
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const [activity, setActivity] = useState("");
  const [lastCategory, setLastCategory] = useState("");
  const transcript = useRef<HTMLDivElement>(null);
  const picker = useRef<HTMLInputElement>(null);
  const portable = window.location.protocol === "file:" || !!document.querySelector('meta[name="credivault-portable"]');

  useEffect(() => {
    const log = transcript.current;
    if (log) log.scrollTop = log.scrollHeight;
  }, [turns, activity, open]);

  function reply(question: string, answer: string, link?: ReplyLink, modelContext = false) {
    setTurns(current => [...current.slice(-19), { question, answer, link, modelContext }]);
  }

  async function ask(value: string) {
    const prompt = value.trim();
    if (!prompt || busy) return;
    setQuestion("");
    const topic = topics.find(item => item.match.test(prompt));
    const publicAnswer = siteGuidance.find(item => item.match.test(prompt));
    if (topic === topics[2] && !publicAnswer) {
      if (portable) {
        reply(prompt, "Open the running CrediVault site and sign in as an applicant to check your status.");
        return;
      }
      setBusy(true);
      setActivity("Checking your applications…");
      try {
        let applications: { loan_category: string; status: string }[];
        try {
          const { data } = await axios.get<typeof applications>("/api/v1/applications/mine", { timeout: 8000 });
          applications = data;
        } catch (error) {
          if (!axios.isAxiosError(error) || error.response?.status !== 403) throw error;
          const { data: identity } = await axios.get<{ account_kind: string; demo_applicant: boolean }>("/api/v1/auth/me", { timeout: 8000 });
          if (identity.account_kind !== "applicant" || !identity.demo_applicant) throw error;
          const { data } = await axios.get<{ applications: { category: string; status: string }[] }>("/api/v1/demo-applications", { timeout: 8000 });
          applications = data.applications.map(item => ({ loan_category: item.category, status: item.status }));
        }
        const summary = applications.slice(0, 5).map(item => {
          const category = loanCategories.find(loan => loan.slug === item.loan_category)?.title ?? "Loan application";
          return `${category} — ${statusLabels[item.status] ?? "See workspace"}`;
        });
        reply(prompt, summary.length ? summary.join("\n") : "You have no submitted applications yet.", "history");
      } catch (error) {
        const status = axios.isAxiosError(error) ? error.response?.status : undefined;
        reply(prompt, status === 401 || status === 403 ? "Sign in as an applicant to see your own application status. Staff can check assigned cases in the staff workspace." : "Application status is temporarily unavailable. Try again from your workspace.");
      } finally {
        setBusy(false);
        setActivity("");
      }
      return;
    }
    const named = loanCategories.find(loan => prompt.toLowerCase().includes(loan.title.toLowerCase()));
    const category = named ?? loanCategories.find(loan => loan.slug === lastCategory);
    if (named) setLastCategory(named.slug);
    if (topic === topics[1] && category) {
      reply(prompt, `Examples for ${category.title}: ${category.documents.join("; ")}. Open your application checklist for the proofs requested in your case.`);
      return;
    }
    if (topic === topics[3] && category && /\beligib/i.test(prompt)) {
      reply(prompt, `Common review factors for ${category.title}:\n${category.eligibility.map(factor => `• ${factor}`).join("\n")}`);
      return;
    }
    const words = searchWords(prompt);
    const related = catalog.map(faq => ({ faq, score: [...words].filter(word => faq.words.has(word)).length }))
      .sort((left, right) => right.score - left.score)[0];
    const greeting = /^(hi|hello|hey|good morning|good afternoon|good evening|namaste)[!.?\s]*$/i.test(prompt)
      ? "Hello! I’m CrediMate. I can help with applications, documents, eligibility, inspection, verification, and EMI. What would you like to know?"
      : undefined;
    const builtIn = publicAnswer?.answer ?? topic?.answer ?? named?.overview ?? greeting;
    if (!builtIn && !portable) {
      setBusy(true);
      setActivity("CrediMate is thinking…");
      try {
        const history = turns.filter(turn => turn.modelContext).slice(-6).flatMap(turn => [
          { role: "user", content: turn.question },
          { role: "assistant", content: turn.answer.slice(0, 4000) },
        ]);
        const { data } = await axios.post<{ answer: string }>("/api/v1/credimate/chat", {
          messages: [...history, { role: "user", content: prompt }],
        }, { timeout: 50000 });
        reply(prompt, data.answer, undefined, true);
      } catch (error) {
        if (axios.isAxiosError(error) && error.response?.status === 429) {
          reply(prompt, "Gemini’s request limit was reached. Try again later or choose a suggested question.");
          return;
        }
        if (axios.isAxiosError(error) && error.response?.headers?.["x-credimate-upstream-status"] === "503") {
          reply(prompt, "Gemini is temporarily unavailable. Try asking again in a moment, or choose a suggested question.");
          return;
        }
        reply(prompt, related.score >= 2 ? related.faq.answer :
          "AI replies are temporarily unavailable. I can still help with applications, documents, eligibility, inspections, or EMI. Try a suggested question.");
      } finally {
        setBusy(false);
        setActivity("");
      }
      return;
    }
    reply(prompt, builtIn ??
      (related.score >= 2 ? related.faq.answer : "Open the running CrediVault site to ask open-ended questions."), publicAnswer?.link, Boolean(builtIn));
  }

  async function upload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file || busy) return;
    const label = "Identify this document";
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || file.size > 8 * 1024 * 1024) {
      reply(label, "Choose a JPG, PNG or WebP image up to 8 MB.");
      return;
    }
    setBusy(true);
    setActivity("Reading the image on this device…");
    try {
      const type = await identifyDocumentImage(file);
      reply(label, type ? `Likely document type: ${type}. This identifies the type only. An authorized reviewer verifies documents submitted in the application.`
        : "I couldn’t identify the document clearly. Try a sharp photo of one card or page with its heading visible.");
    } catch {
      reply(label, "The image could not be read. Try a clear JPG or PNG image.");
    } finally {
      setBusy(false);
      setActivity("");
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void ask(question);
  }

  function newChat() {
    setTurns([]);
    setQuestion("");
    setLastCategory("");
  }

  return <>
    <button className="credimate-launch" type="button" onClick={openDialog} aria-haspopup="dialog">
      <img src={robotImage} alt="" width="56" height="56" /><span>CrediMate</span>
    </button>
    {open && <Modal title="CrediMate" className="credimate-dialog" headerIcon={<img src={robotImage} alt="" width="38" height="38" />} onClose={closeDialog}>
      <div className="credimate-layout">
        <aside className="credimate-sidebar">
          <button className="credimate-new" type="button" disabled={busy} onClick={newChat}><Plus size={17} /> New chat</button>
          <h3>Suggested questions</h3>
          <div className="credimate-topics">
            {topics.map((topic, index) => {
              const Icon = topicIcons[index];
              return <button key={topic.label} type="button" disabled={busy} onClick={() => void ask(topic.label)}><Icon size={16} /><span>{topic.label}</span></button>;
            })}
          </div>
        </aside>
        <div className="credimate-conversation">
          <div className="credimate-transcript" ref={transcript} role="status" aria-atomic="false">
            {!turns.length && !activity && <div className="credimate-welcome">
              <img src={robotImage} alt="" width="116" height="116" />
              <h3>How can I help?</h3>
              <p>Ask about a loan, check your application, or identify a document image.</p>
            </div>}
            {turns.map((turn, index) => <div className="credimate-turn" key={`${index}-${turn.question}`}>
              <div className="credimate-question">{turn.question}</div>
              <div className="credimate-reply">
                <img src={robotImage} alt="" width="36" height="36" />
                <div className="credimate-answer">{turn.answer}
                  {turn.link && <div><Link to={replyLinks[turn.link].to} state={replyLinks[turn.link].state} onClick={closeDialog}>{replyLinks[turn.link].label} <ArrowUpRight size={15} /></Link></div>}
                </div>
              </div>
            </div>)}
            {activity && <div className="credimate-reply"><img src={robotImage} alt="" width="36" height="36" /><div className="credimate-answer">{activity}</div></div>}
          </div>
          <div className="credimate-composer">
            <form className="credimate-form" onSubmit={submit}>
              <input type="file" aria-label="Document image" ref={picker} hidden accept="image/jpeg,image/png,image/webp" onChange={upload} />
              <button type="button" className="credimate-attach" aria-label="Add document image" title="Identify a document image" disabled={busy || portable} onClick={() => picker.current?.click()}><ImagePlus size={21} /></button>
              <label className="sr-only" htmlFor="credimate-question">Ask CrediMate</label>
              <input id="credimate-question" type="text" maxLength={240} autoComplete="off" placeholder="Ask CrediMate" value={question} onChange={event => setQuestion(event.target.value)} />
              <button type="submit" className="credimate-send" aria-label="Send question" disabled={busy || !question.trim()}><ArrowUp size={21} /></button>
            </form>
            <small className="credimate-upload-note"><ShieldCheck size={14} />{portable ? "Open the hosted site to identify images." : "Open-ended questions go to Gemini. Keep personal details out of chat. Image identification runs on this device."}</small>
          </div>
        </div>
      </div>
    </Modal>}
  </>;
}
