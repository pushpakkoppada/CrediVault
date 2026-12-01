"""Deterministic, explainable first-pass document rules for applicant circumstances.

These are workflow examples, not legal or lender policy. Production rules must be
reviewed and versioned by an authorized lender administrator.
"""

RULE_SET_VERSION = "document-rules-1.0"

PURPOSE_OPTIONS = {
    "personal": [("general", "General personal expense"), ("medical", "Medical expense"), ("education", "Education expense"), ("wedding", "Wedding expense"), ("travel", "Travel expense"), ("debt_consolidation", "Refinance or consolidate existing debt"), ("other", "Other personal purpose")],
    "home": [("purchase_new", "Purchase a new property"), ("purchase_resale", "Purchase a resale property"), ("construction", "Construct a home"), ("extension", "Extend a home"), ("renovation", "Renovate a home"), ("balance_transfer", "Transfer an existing home loan")],
    "education": [("domestic", "Study in India"), ("overseas", "Study abroad")],
    "vehicle": [("new_vehicle", "Buy a new vehicle"), ("used_vehicle", "Buy a used vehicle")],
    "business": [("working_capital", "Working capital"), ("expansion", "Business expansion"), ("machinery", "Purchase machinery or equipment"), ("commercial_property", "Purchase or improve commercial property"), ("new_business", "Start a business"), ("other_business", "Other business purpose")],
    "agriculture": [("crop", "Crop or seasonal costs"), ("equipment", "Farm machinery or equipment"), ("irrigation", "Irrigation or farm development"), ("livestock", "Animal husbandry or dairy"), ("fisheries", "Fisheries"), ("other_agriculture", "Other agriculture purpose")],
    "medical": [("hospitalization", "Hospitalization"), ("surgery", "Surgery"), ("outpatient", "Outpatient treatment"), ("reimbursement", "Reimburse a medical expense"), ("other_medical", "Other medical expense")],
}


def generate_requirements(loan_category: str, employment_type: str, context: dict | None = None) -> list[dict]:
    context = context or {}
    purpose_type = context.get("purpose_type")
    allowed_purposes = {key for key, _ in PURPOSE_OPTIONS.get(loan_category, [])}
    if purpose_type not in allowed_purposes:
        purpose_type = None

    requirements: list[dict] = []
    seen: set[str] = set()

    def add(doc_id: str, label: str, classification: str, reason: str, applicable: bool = True):
        if doc_id in seen:
            return
        seen.add(doc_id)
        requirements.append({
            "id": doc_id,
            "label": label,
            "classification": classification if applicable else "not_applicable",
            "reason": reason if applicable else "This proof does not apply to the selected purpose or circumstances.",
        })

    add("identity", "Applicant identity proof", "mandatory", "Needed for applicant identity checks; accepted alternatives depend on the applicable KYC policy.")
    add("address", "Current address proof", "mandatory", "Needed for address checks; accepted alternatives depend on the applicable KYC policy.")
    add("pan_form60", "PAN card or Form 60", "conditional", "Provide the applicable item where required by the lender and KYC rules.")
    add("bank_statements", "Recent bank statements or approved alternative", "mandatory", "Used for financial review; an approved alternative may be accepted.")

    applicant_type = context.get("applicant_type") or employment_type
    add("age_proof", "Date-of-birth or age evidence", "conditional", "Provide only when age verification is required by the applicable process.", context.get("age") is not None)
    if applicant_type == "student":
        add("salary_slips", "Applicant salary slips", "not_applicable", "Students are not expected to provide personal salary slips.", False)
        add("coapplicant_kyc", "Co-applicant / parent or guardian identity and address proof", "mandatory" if context.get("has_co_applicant") else "conditional", "Needed when a supporting party is included; students are not expected to provide salary slips.", context.get("has_co_applicant") is not False)
        add("coapplicant_income", "Co-applicant / parent or guardian income proof", "mandatory" if context.get("has_co_applicant") else "conditional", "Use the supporting party's financial evidence where applicable.", context.get("has_co_applicant") is not False)
        add("income", "Applicant income proof", "not_applicable", "A student is not expected to have personal salary income.", False)
    elif applicant_type == "salaried":
        add("salary_slips", "Recent salary slips", "mandatory", "Typical evidence for salaried income; lender policy may accept alternatives.")
        add("employer_proof", "Employment certificate, appointment letter or employee ID", "conditional", "Provide when employment confirmation is requested.")
        add("income_tax", "Form 16 or income-tax return", "conditional", "Provide when requested for the assessment.")
    elif applicant_type in {"self_employed", "professional"}:
        add("income_tax", "Income-tax returns and income computation", "mandatory", "Typical evidence for self-employed or professional income; accepted periods vary.")
        add("business_finances", "Business bank statements and financial statements", "mandatory", "Used to review business income and cash flow.")
        add("business_existence", "Business registration, licence or professional registration", "conditional", "Provide the records relevant to the business or profession.")
    elif applicant_type == "pensioner":
        add("pension_proof", "Pension Payment Order or pension statement", "mandatory", "Typical evidence for pension income.")
        add("income", "Pension-account statement", "mandatory", "Used to review pension receipts and account activity.")
    elif applicant_type == "farmer" or employment_type == "agriculture":
        add("farm_income", "Agricultural income or cultivation evidence", "conditional", "Relevant where the assessment uses farm income; land ownership is not assumed.")
    else:
        add("income", "Income-source evidence or approved alternative", "mandatory", "Provide evidence appropriate to the declared income source.")

    add("existing_obligations", "Existing loan or repayment details", "conditional", "Provide where existing obligations are declared or requested.")
    add("coapplicant_kyc", "Co-applicant identity and address proof", "mandatory" if context.get("has_co_applicant") else "conditional", "Needed only when a co-applicant is included.", context.get("has_co_applicant") is not False)
    add("coapplicant_income", "Co-applicant income proof", "mandatory" if context.get("has_co_applicant") else "conditional", "Needed only when a co-applicant is included.", context.get("has_co_applicant") is not False)
    add("guarantor_kyc", "Guarantor identity, address and financial proof", "mandatory" if context.get("has_guarantor") else "conditional", "Needed only when a guarantor is included or required.", context.get("has_guarantor") is not False)

    if loan_category == "personal":
        add("personal_purpose", "Records supporting the personal expense", "conditional", "Provide when available or requested for the selected expense.", purpose_type is None or purpose_type not in {"general", "travel", "other"})
        add("debt_statements", "Existing lender statements or foreclosure details", "conditional", "Needed for a debt-transfer or consolidation purpose.", purpose_type in {None, "debt_consolidation"})
    elif loan_category == "home":
        add("sale_agreement", "Agreement for sale or allotment letter", "mandatory" if purpose_type in {"purchase_new", "purchase_resale"} else "conditional", "Property purchase evidence applies to purchase cases; select a purpose if this application predates the purpose checklist.", purpose_type is None or purpose_type in {"purchase_new", "purchase_resale"})
        add("property_title", "Property title or ownership documents", "conditional", "Needed for secured property assessment when applicable.", context.get("secured") is not False and purpose_type != "balance_transfer")
        add("construction_plan", "Approved plan or building permission", "conditional", "Needed for construction or extension where applicable.", purpose_type is None or purpose_type in {"construction", "extension"})
        add("work_estimate", "Architect, engineer or contractor estimate", "mandatory" if purpose_type in {"construction", "extension", "renovation"} else "conditional", "Needed to support construction, extension or renovation costs.", purpose_type is None or purpose_type in {"construction", "extension", "renovation"})
        add("property_tax", "Property tax receipts or society records", "conditional", "May be requested for an existing or resale property.", purpose_type in {"purchase_resale", "renovation", "extension"})
        add("prior_loan", "Existing home-loan statement and foreclosure letter", "mandatory" if purpose_type == "balance_transfer" else "conditional", "Needed to review a home-loan balance transfer.", purpose_type is None or purpose_type == "balance_transfer")
        add("property_valuation", "Property valuation or legal/title report", "conditional", "Obtained or reviewed where the secured-lending process requires it.", context.get("secured") is not False)
    elif loan_category == "education":
        add("admission", "Admission or offer letter", "mandatory", "Supports the course and institution selected.", True)
        add("education_cost", "Fee schedule and estimated education expenses", "mandatory", "Supports the requested education amount.", True)
        add("academic", "Academic marksheets and examination results", "conditional", "Relevant academic records may be requested for the course.")
        add("passport", "Passport", "mandatory" if purpose_type == "overseas" else "conditional", "Needed for overseas study applications.", purpose_type in {None, "overseas"})
        add("visa", "Student visa, when issued and required", "conditional", "Applies to overseas education when the visa is available or requested.", purpose_type in {None, "overseas"})
        add("collateral", "Collateral title and valuation documents", "mandatory" if context.get("secured") and context.get("collateral_available") else "conditional", "Needed only when collateral is offered.", context.get("secured") is not False and context.get("collateral_available") is not False)
    elif loan_category == "vehicle":
        add("vehicle_quote", "Dealer quotation or pro forma invoice", "mandatory", "Supports the vehicle price and requested amount.")
        add("vehicle_rc", "Existing Registration Certificate and ownership-transfer details", "mandatory" if purpose_type == "used_vehicle" else "conditional", "Required for a used-vehicle transaction, subject to lender policy.", purpose_type in {None, "used_vehicle"})
        add("vehicle_valuation", "Used-vehicle valuation or condition report", "conditional", "May be requested for a used vehicle.", purpose_type == "used_vehicle")
        add("vehicle_insurance", "Vehicle insurance evidence", "conditional", "Provide when already available or required at the relevant stage.")
        add("driving_licence", "Driving licence", "optional", "May be useful but is not the only acceptable identity proof.")
    elif loan_category == "business":
        constitution = context.get("business_constitution")
        constitution_docs = {
            "sole_proprietorship": ("Proprietor KYC and applicable business registration/licence", "Business ownership and authority evidence for a sole proprietorship."),
            "partnership": ("Partnership deed, firm PAN and partner KYC", "Constitution and partner evidence for a partnership."),
            "llp": ("LLP incorporation certificate, LLP agreement and designated-partner KYC", "Constitution evidence for an LLP."),
            "private_company": ("Certificate of incorporation, company PAN, MOA/AOA and director KYC", "Company constitution and director authority evidence."),
            "public_company": ("Incorporation certificate, company PAN, MOA/AOA and board authorization", "Company constitution and signing authority evidence."),
            "trust_society": ("Trust deed or governing documents and registration evidence", "Constitution and authorized-signatory evidence for the organization."),
        }
        if constitution in constitution_docs:
            label, reason = constitution_docs[constitution]
            add("business_constitution", label, "mandatory", reason)
        else:
            add("business_constitution", "Business constitution and authority documents", "conditional", "Choose a business constitution to receive the precise checklist.")
        add("business_purpose", "Business plan, project report or proof of loan use", "mandatory", "Supports the stated business purpose.")
        add("working_capital", "Stock, debtor/creditor details or cash-flow evidence", "conditional", "Relevant to a working-capital request.", purpose_type == "working_capital")
        add("machinery_quote", "Machinery or equipment quotation", "mandatory" if purpose_type == "machinery" else "not_applicable", "Needed for a machinery purchase.", purpose_type == "machinery")
        add("commercial_property", "Commercial property title, sale or valuation documents", "mandatory" if purpose_type == "commercial_property" else "not_applicable", "Needed when business funds are for commercial property.", purpose_type == "commercial_property")
    elif loan_category == "agriculture":
        land_status = context.get("agriculture_land_status")
        add("land_title", "Land ownership records", "mandatory" if land_status == "owner" else "conditional", "Applies to owner-cultivators; it is not demanded from tenant farmers or sharecroppers.", land_status in {None, "owner"})
        add("tenant_evidence", "Lease, tenancy or sharecropping evidence", "mandatory" if land_status in {"tenant", "sharecropper"} else "conditional", "Use permitted cultivation evidence when the applicant does not own the land.", land_status in {None, "tenant", "sharecropper"})
        add("crop_details", "Crop, season and cultivation details", "mandatory" if purpose_type == "crop" else "conditional", "Supports crop-loan or seasonal-cost assessment.")
        add("farm_equipment_quote", "Farm equipment quotation or invoice", "mandatory" if purpose_type == "equipment" else "not_applicable", "Needed for equipment financing.", purpose_type == "equipment")
        add("farm_project", "Project estimate, technical plan or vendor quotation", "mandatory" if purpose_type in {"irrigation", "livestock", "fisheries"} else "not_applicable", "Supports the selected irrigation or allied-agriculture purpose.", purpose_type in {"irrigation", "livestock", "fisheries"})
        add("fpo_group", "FPO, SHG, JLG or cooperative registration", "conditional", "Needed when applying through a farmer group or organization.", land_status == "group")
    elif loan_category == "medical":
        add("medical_cost", "Hospital or treatment cost estimate, invoice or bill", "mandatory", "Supports the stated medical expense.")
        add("patient_relationship", "Patient relationship evidence", "conditional", "Needed if the applicant is not the patient.", bool(context.get("patient_is_applicant") is False))
        add("medical_records", "Relevant prescription, admission note or treatment summary", "conditional", "Only necessary records for the stated treatment should be provided.", purpose_type is None or purpose_type in {"hospitalization", "surgery", "outpatient", "other_medical"})
        add("discharge_summary", "Discharge summary and bills", "mandatory" if purpose_type == "reimbursement" else "conditional", "Needed for a post-treatment reimbursement request.", purpose_type is None or purpose_type == "reimbursement")

    add("guarantor_details", "Guarantor financial evidence", "conditional", "Needed only if required by the applicable lender or scheme.", not bool(context.get("has_guarantor")))
    return requirements


def apply_requirement_policies(requirements: list[dict], policies: dict[str, str]) -> list[dict]:
    """Apply explicit category-wide classifications set by the Main Administrator."""
    result = []
    for item in requirements:
        classification = policies.get(item["id"])
        if classification:
            result.append({
                **item,
                "classification": classification,
                "reason": "Classification set by the Main Administrator for this loan category.",
            })
        else:
            result.append(item)
    return result


def document_requirement_catalog(loan_category: str) -> list[dict]:
    """Return every proof option available across a category's supported contexts."""
    if loan_category not in PURPOSE_OPTIONS:
        return []

    profiles = [
        ("salaried", "salaried"), ("self_employed", "self_employed"),
        ("professional", "self_employed"), ("pensioner", "other"),
        ("student", "other"), ("farmer", "agriculture"), ("other", "other"),
    ]
    catalog: dict[str, dict] = {}
    for purpose_type in [None, *(key for key, _ in PURPOSE_OPTIONS[loan_category])]:
        for applicant_type, employment_type in profiles:
            for has_co_applicant in (False, True):
                for has_guarantor in (False, True):
                    for secured in (False, True):
                        land_statuses = (None, "owner", "tenant", "sharecropper", "group") if loan_category == "agriculture" else (None,)
                        constitutions = (None, "sole_proprietorship", "partnership", "llp", "private_company", "public_company", "trust_society") if loan_category == "business" else (None,)
                        for land_status in land_statuses:
                            for constitution in constitutions:
                                context = {
                                    "purpose_type": purpose_type,
                                    "applicant_type": applicant_type,
                                    "age": 30,
                                    "has_co_applicant": has_co_applicant,
                                    "has_guarantor": has_guarantor,
                                    "secured": secured,
                                    "collateral_available": secured,
                                    "patient_is_applicant": False,
                                }
                                if constitution:
                                    context["business_constitution"] = constitution
                                if land_status:
                                    context["agriculture_land_status"] = land_status
                                for item in generate_requirements(loan_category, employment_type, context):
                                    catalog.setdefault(item["id"], {
                                        "id": item["id"],
                                        "label": item["label"],
                                        "_classifications": set(),
                                    })
                                    catalog[item["id"]]["_classifications"].add(item["classification"])

    result = []
    for item in catalog.values():
        classifications = item.pop("_classifications")
        item["default_classification"] = next(iter(classifications)) if len(classifications) == 1 else "contextual"
        if loan_category == "business" and item["id"] == "business_constitution":
            item["label"] = "Business constitution and authority documents"
        result.append(item)
    return sorted(result, key=lambda item: (item["label"].casefold(), item["id"]))
