export type LoanCategory = {
  slug: string;
  title: string;
  shortDescription: string;
  purpose: string;
  overview: string;
  eligibility: string[];
  documents: string[];
  incomeDetails: string;
  verification: string;
};

export type DocumentRequirement = { id: string; label: string; classification: "mandatory" | "conditional" | "optional" | "not_applicable"; reason: string };

export const purposeOptions: Record<string, [string, string][]> = {
  personal: [["general", "General personal expense"], ["medical", "Medical expense"], ["education", "Education expense"], ["wedding", "Wedding expense"], ["travel", "Travel expense"], ["debt_consolidation", "Refinance or consolidate existing debt"], ["other", "Other personal purpose"]],
  home: [["purchase_new", "Purchase a new property"], ["purchase_resale", "Purchase a resale property"], ["construction", "Construct a home"], ["extension", "Extend a home"], ["renovation", "Renovate a home"], ["balance_transfer", "Transfer an existing home loan"]],
  education: [["domestic", "Study in India"], ["overseas", "Study abroad"]],
  vehicle: [["new_vehicle", "Buy a new vehicle"], ["used_vehicle", "Buy a used vehicle"]],
  business: [["working_capital", "Working capital"], ["expansion", "Business expansion"], ["machinery", "Purchase machinery or equipment"], ["commercial_property", "Purchase or improve commercial property"], ["new_business", "Start a business"], ["other_business", "Other business purpose"]],
  agriculture: [["crop", "Crop or seasonal costs"], ["equipment", "Farm machinery or equipment"], ["irrigation", "Irrigation or farm development"], ["livestock", "Animal husbandry or dairy"], ["fisheries", "Fisheries"], ["other_agriculture", "Other agriculture purpose"]],
  medical: [["hospitalization", "Hospitalization"], ["surgery", "Surgery"], ["outpatient", "Outpatient treatment"], ["reimbursement", "Reimburse a medical expense"], ["other_medical", "Other medical expense"]],
};

export const loanCategories: LoanCategory[] = [
  {
    slug: "personal",
    title: "Personal Loan",
    shortDescription: "For planned personal expenses.",
    purpose: "Personal expenses that do not fit another loan category.",
    overview: "A personal loan application is reviewed using the applicant’s stated purpose, income, current obligations and supporting records.",
    eligibility: ["Identity and contact details can be verified.", "Income and existing obligations can be reviewed.", "The requested amount and repayment period fit the applicable provider’s criteria."],
    documents: ["Identity and address evidence", "Income or employment evidence, where applicable", "Records of current loan obligations, if requested", "Documents supporting the stated loan purpose, if needed"],
    incomeDetails: "Applicants may be asked to describe their employment, business or other regular income and provide supporting evidence.",
    verification: "Identity, income and supporting documents may be reviewed by authorized staff. Credit information requires applicant consent and authorized access.",
  },
  {
    slug: "home",
    title: "Home Loan",
    shortDescription: "For housing and home needs.",
    purpose: "A home purchase, construction, renovation or another housing-related purpose.",
    overview: "A home loan application may include information about the applicant’s finances and the property or work connected to the request.",
    eligibility: ["Applicant identity and address can be verified.", "Income and monthly commitments can be assessed.", "Property and purpose documents are available for review, as applicable."],
    documents: ["Identity and address evidence", "Income and employment or business records", "Property ownership or transaction records, as applicable", "Construction, renovation or purchase estimates, where relevant"],
    incomeDetails: "Employment income, business income or another declared income source may be considered with current financial obligations.",
    verification: "Authorized reviewers may check identity, financial evidence and property documents. Property requirements depend on the applicable provider and purpose.",
  },
  {
    slug: "education",
    title: "Education Loan",
    shortDescription: "For education and study costs.",
    purpose: "Tuition, course-related costs and other education expenses described in the application.",
    overview: "An education loan application can include course, institution and fee information alongside the applicant’s or supporting party’s financial details.",
    eligibility: ["Course and institution details can be provided.", "The requested education costs can be supported with records.", "Applicant and supporting-party details, where relevant, can be reviewed."],
    documents: ["Identity and address evidence", "Admission, enrollment or fee documents", "Course or academic records, if requested", "Income and identity evidence for a supporting party, where applicable"],
    incomeDetails: "The applicant’s and any relevant supporting party’s income information may be reviewed according to the applicable provider’s criteria.",
    verification: "Course, fee, identity and financial evidence may be checked by authorized reviewers. Only documents needed for assessment should be collected.",
  },
  {
    slug: "vehicle",
    title: "Vehicle Loan",
    shortDescription: "For a vehicle purchase.",
    purpose: "The purchase of a vehicle for personal, family or work use.",
    overview: "A vehicle loan request may include the vehicle details and price evidence together with the applicant’s financial information.",
    eligibility: ["Applicant identity and contact information can be verified.", "Income and current obligations can be reviewed.", "Vehicle and purchase details can be supported with a quotation or invoice."],
    documents: ["Identity and address evidence", "Income and employment or business records", "Vehicle quotation, pro forma invoice or purchase record", "Additional vehicle records requested for the specific application"],
    incomeDetails: "Declared income and monthly commitments may be assessed to understand the requested amount and repayment period.",
    verification: "Authorized reviewers may verify applicant records and vehicle purchase details. Any asset checks depend on the applicable provider’s process.",
  },
  {
    slug: "business",
    title: "Business Loan",
    shortDescription: "For commercial and business needs.",
    purpose: "Business expenses such as equipment, working capital or a planned commercial activity.",
    overview: "A business loan application may describe the business, how funds will be used and the records that support its financial position.",
    eligibility: ["Business ownership or authority can be established, where relevant.", "The business purpose and requested amount can be explained.", "Available business and income records can be reviewed."],
    documents: ["Applicant identity and address evidence", "Business registration or ownership records, where applicable", "Available income, tax or financial statements, if requested", "Business plan, quotations or other records supporting the stated purpose"],
    incomeDetails: "Business revenue, operating history and the applicant’s other declared income may be reviewed where relevant to the request.",
    verification: "Authorized reviewers may inspect business and financial records. Requirements vary by business type and the applicable provider.",
  },
  {
    slug: "agriculture",
    title: "Agriculture Loan",
    shortDescription: "For agriculture-related needs.",
    purpose: "Agriculture, cultivation, equipment or other farming-related expenses.",
    overview: "An agriculture loan application may describe the farming activity, planned use of funds and records available to support the request.",
    eligibility: ["The agriculture-related purpose can be described.", "Relevant income or farming activity can be reviewed.", "Supporting land, lease or activity records can be provided when they apply."],
    documents: ["Applicant identity and address evidence", "Records describing the farming activity or requested expense", "Land, lease or cultivation records, where relevant", "Equipment quotations, crop estimates or other purpose evidence, if requested"],
    incomeDetails: "Seasonal income, farming activity and other declared income may be considered in context. A single income pattern may not fit every applicant.",
    verification: "Authorized reviewers may check the stated purpose and supporting records. Field verification may be arranged when the assigned review process requires it.",
  },
  {
    slug: "medical",
    title: "Medical Loan",
    shortDescription: "For medical expenses.",
    purpose: "Medical treatment or related expenses described in the application.",
    overview: "A medical loan request may include a cost estimate or bill to explain the requested amount. Medical details should be limited to what the assessment needs.",
    eligibility: ["The expense and requested amount can be explained.", "Applicant identity and financial details can be reviewed.", "Relevant cost evidence can be provided, where available."],
    documents: ["Applicant identity and address evidence", "Hospital or provider estimate, invoice or bill, if available", "Financial or income evidence requested for the assessment", "Only the medical records necessary to support the stated expense"],
    incomeDetails: "Declared income, existing commitments and the requested amount may be reviewed together. Medical information should only be collected when it is needed for the stated purpose.",
    verification: "Authorized staff may verify cost evidence and applicant records. Access to sensitive medical information should be limited to authorized reviewers and necessary records.",
  },
];
