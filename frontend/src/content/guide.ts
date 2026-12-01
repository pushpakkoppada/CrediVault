export type PortalKind = "applicant" | "staff";

export const journey = [
  { title: "Submit your application", details: "Choose a loan category and provide your details and supporting documents." },
  { title: "Verify the evidence", details: "Officers check the records and arrange a field visit when one is required." },
  { title: "Receive a human decision", details: "The responsible administrator reviews the evidence and the reasons given by the rule engine." },
];

export const staffGuide = [
  { title: "Field Officer", details: "Conduct assigned inspections, collect evidence and send findings to District Administration." },
  { title: "District Administration", details: "Review district applications, assign field officers and escalate cases where required." },
  { title: "State Administration", details: "Review state-level cases and district escalations, and refer cases to the Main Administrator." },
  { title: "Main Administrator", details: "Oversee the system, maintain the prototype policies and review cases at the highest authority level." },
];
