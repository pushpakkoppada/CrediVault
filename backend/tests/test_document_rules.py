import unittest

from app.document_rules import PURPOSE_OPTIONS, generate_requirements


class DocumentRuleTests(unittest.TestCase):
    def items(self, category, employment="salaried", **context):
        return {row["id"]: row for row in generate_requirements(category, employment, context)}

    def test_every_loan_category_gets_a_classified_common_checklist(self):
        for category in PURPOSE_OPTIONS:
            with self.subTest(category=category):
                rows = self.items(category)
                self.assertEqual(rows["identity"]["classification"], "mandatory")
                self.assertEqual(rows["address"]["classification"], "mandatory")
                self.assertIn(rows["bank_statements"]["classification"], {"mandatory", "conditional", "optional", "not_applicable"})
                self.assertTrue(all(row["reason"] for row in rows.values()))

    def test_home_purchase_and_renovation_require_different_proofs(self):
        purchase = self.items("home", purpose_type="purchase_resale", secured=True)
        renovation = self.items("home", purpose_type="renovation", secured=True)
        self.assertEqual(purchase["sale_agreement"]["classification"], "mandatory")
        self.assertEqual(purchase["work_estimate"]["classification"], "not_applicable")
        self.assertEqual(renovation["work_estimate"]["classification"], "mandatory")
        self.assertEqual(renovation["sale_agreement"]["classification"], "not_applicable")

    def test_education_location_controls_passport_requirement(self):
        overseas = self.items("education", purpose_type="overseas")
        domestic = self.items("education", purpose_type="domestic")
        self.assertEqual(overseas["passport"]["classification"], "mandatory")
        self.assertEqual(domestic["passport"]["classification"], "not_applicable")

    def test_vehicle_condition_controls_registration_documents(self):
        used = self.items("vehicle", purpose_type="used_vehicle")
        new = self.items("vehicle", purpose_type="new_vehicle")
        self.assertEqual(used["vehicle_rc"]["classification"], "mandatory")
        self.assertEqual(new["vehicle_rc"]["classification"], "not_applicable")
        self.assertEqual(used["driving_licence"]["classification"], "optional")

    def test_tenant_farmer_is_not_required_to_submit_land_title(self):
        rows = self.items("agriculture", employment="agriculture", purpose_type="crop", agriculture_land_status="tenant")
        self.assertEqual(rows["land_title"]["classification"], "not_applicable")
        self.assertEqual(rows["tenant_evidence"]["classification"], "mandatory")

    def test_student_is_not_required_to_provide_salary_slips(self):
        rows = self.items("education", purpose_type="domestic", applicant_type="student", has_co_applicant=True)
        self.assertEqual(rows["salary_slips"]["classification"], "not_applicable")
        self.assertEqual(rows["coapplicant_income"]["classification"], "mandatory")

    def test_business_constitution_changes_the_requested_proof(self):
        rows = self.items("business", purpose_type="working_capital", business_constitution="partnership")
        self.assertEqual(rows["business_constitution"]["classification"], "mandatory")
        self.assertIn("Partnership deed", rows["business_constitution"]["label"])
        self.assertEqual(rows["working_capital"]["classification"], "conditional")

    def test_unselected_conditions_remain_conditional_not_not_applicable(self):
        rows = self.items("education")
        self.assertEqual(rows["passport"]["classification"], "conditional")


if __name__ == "__main__":
    unittest.main()
