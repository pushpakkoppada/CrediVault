export type FaqCategory = "Applications" | "Review" | "EMI calculator" | "System status";

export type FaqEntry = {
  category: FaqCategory;
  question: string;
  answer: string;
};

export const faqCategories: FaqCategory[] = ["Applications", "Review", "EMI calculator", "System status"];

export const faqEntries: FaqEntry[] = [
  {
    category: "Applications",
    question: "Who can create an account?",
    answer: "Public registration is for applicants. Staff accounts are created through an authorized administrative process, not the applicant sign-up form.",
  },
  {
    category: "Applications",
    question: "Does registration mean I have been approved for a loan?",
    answer: "No. Registration only starts an application account. An authorized administrator reviews the application and supporting evidence before recording a final decision.",
  },
  {
    category: "Applications",
    question: "How do I sign in after registering?",
    answer: "Applicant accounts are ready immediately after registration. Sign in with the email address and password you chose.",
  },
  {
    category: "Applications",
    question: "How can I reset an applicant password?",
    answer: "Select Forgot your password? at sign-in. Request a reset code, then enter the code provided by your administrator and choose a new password.",
  },
  {
    category: "Applications",
    question: "Which documents should I provide?",
    answer: "Requirements depend on the loan category, provider and application. The category pages show examples; follow the instructions from the applicable provider and submit only requested documents.",
  },
  {
    category: "Review",
    question: "Does an eligibility recommendation guarantee loan approval?",
    answer: "No. A recommendation is decision support based on configured rules and available evidence. It is not a loan offer, approval or guarantee. An authorized human reviewer makes the final decision.",
  },
  {
    category: "Review",
    question: "How is credit information checked?",
    answer: "Credit information should be accessed only with applicant consent and through an authorized source. If a live authorized service is unavailable, staff may review a report supplied by the applicant when appropriate.",
  },
  {
    category: "EMI calculator",
    question: "How does the EMI calculator work?",
    answer: "Enter the principal amount, annual interest rate and repayment tenure. Tenure may be entered in months or years. The calculator estimates an equal monthly payment and its total repayment and interest.",
  },
  {
    category: "EMI calculator",
    question: "Are the calculator’s rate and payment figures an offer from a lender?",
    answer: "No. The rate is entered by you and is not preselected. The estimate excludes fees and charges and may differ from the provider’s calculation and final terms. A zero interest rate can also be entered for a simple estimate.",
  },
  {
    category: "System status",
    question: "What does System status mean?",
    answer: "It checks whether the CrediVault FastAPI service responds and whether the PostgreSQL schema is ready. Connected means both checks succeeded at that moment. In the standalone preview, services show as unavailable because it is not connected to the backend.",
  },
  {
    category: "System status",
    question: "Why can the site open while System status says unavailable?",
    answer: "The public pages can run as a standalone file or static preview without the API and database. In that mode, the design loads but backend features are not connected. Start the full-stack application to check the API and database together.",
  },
];
