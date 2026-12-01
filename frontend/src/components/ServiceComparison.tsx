const comparisons = [
  {
    feature: "Applying",
    credivault: "Choose from seven loan categories and review your request before sending it.",
    others: "Many apps let you choose an amount and repayment period and apply online.",
  },
  {
    feature: "Documents",
    credivault: "Get a checklist for your loan purpose. See which files need replacing and read any reviewer notes.",
    others: "Many apps ask you to upload ID and income documents.",
  },
  {
    feature: "Understanding the review",
    credivault: "Staff can see why a check was flagged, which details are missing, and what to check next.",
    others: "Apps may show your eligibility or application status. The detail varies by provider.",
  },
  {
    feature: "Getting help",
    credivault: "Ask CrediMate a question, check your application, or identify a document image on your device.",
    others: "Many apps offer help pages, chat, or customer support.",
  },
  {
    feature: "Funding and repayment",
    credivault: "The prototype supports application review and lets you estimate monthly payments.",
    others: "Lending apps may transfer approved funds and let you make repayments.",
  },
];

export function ServiceComparison() {
  return <section className="public-section comparison-section" id="comparison" aria-labelledby="comparison-title">
    <div className="public-section-inner">
      <div className="public-section-heading">
        <h2 id="comparison-title">CrediVault vs. other loan apps</h2>
        <p>CrediVault helps you see what’s happening with your application and what you need to do next. Features vary across providers.</p>
      </div>
      <div className="comparison-table-scroll" role="region" aria-label="Loan service feature comparison" tabIndex={0}>
        <table className="comparison-table">
          <thead><tr>
            <th scope="col">Feature</th><th scope="col">CrediVault</th><th scope="col">Other loan apps</th>
          </tr></thead>
          <tbody>{comparisons.map(row => <tr key={row.feature}>
            <th scope="row">{row.feature}</th><td>{row.credivault}</td><td>{row.others}</td>
          </tr>)}</tbody>
        </table>
      </div>
    </div>
  </section>;
}
