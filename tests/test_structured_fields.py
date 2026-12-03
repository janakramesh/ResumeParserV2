import sys
import unittest
from datetime import date
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from resume_parser.understanding.section_splitter import split_sections_from_regions
from resume_parser.understanding.structured_fields import extract_structured_fields


class TestStructuredFields(unittest.TestCase):

    def test_employment_dates_support_curly_apostrophe_month_year(self):
        for date_range in (
            "Dec’2021 - Jan’2022",
            "Jan’2022 - Jan’2022",
            "Nov’21 - Current",
        ):
            with self.subTest(date_range=date_range):
                result = extract_structured_fields({
                    "experience": f"Software Engineer\nAcme Technologies\n{date_range}"
                })
                record = result["work_experience"][0]
                self.assertEqual(record["employment_dates"], date_range)
                self.assertIsNotNone(record["duration"])

    def test_duration_supports_apostrophe_month_year(self):
        fields = extract_structured_fields({
            "experience": (
                "Software Engineer\nAcme Technologies\n"
                "Dec’2021 - Jan’2022"
            )
        })

        self.assertEqual(fields["work_experience"][0]["duration"], 0.1)

    def test_name_skips_cover_title_and_role(self):
        sections = {
            "header": (
                "Portfolio\n"
                ".\n"
                "Vilas S Khole\n"
                "A Mentor | Leader | Technologist"
            )
        }

        result = extract_structured_fields(sections)

        self.assertEqual(result["name"], "Vilas S Khole")

    def test_name_joins_lines_split_by_ocr(self):
        result = extract_structured_fields({
            "header": "--- PAGE 1 ---\nAIDEN\n\nWILLIAMS"
        })

        self.assertEqual(result["name"], "AIDEN WILLIAMS")

    def test_name_skips_location_and_joins_split_name(self):
        result = extract_structured_fields({
            "header": (
                "+1-(234)-555-1234\n"
                "linkedin.com\n"
                "San Jose, California\n"
                "MADISON\n"
                "TAYLOR\n"
                "VOLUNTEERING"
            )
        })

        self.assertEqual(result["name"], "MADISON TAYLOR")

    def test_name_and_address_can_be_in_objective_section(self):
        result = extract_structured_fields({
            "objective": (
                "Hayden Smith\n"
                "214 Mitre Avenue, Park Hill, 3045 | "
                "04501 123 456 | haydensmith@email.com"
            )
        })

        self.assertEqual(result["name"], "Hayden Smith")
        self.assertEqual(
            result["address"],
            "214 Mitre Avenue, Park Hill, 3045",
        )

    def test_name_in_summary_precedes_personal_dossier_labels(self):
        result = extract_structured_fields({
            "header": "--- PAGE 1 ---",
            "summary": (
                "SURAJ U\n"
                "Mobile: +91-9066274922\n"
                "Business Analyst with three years of experience."
            ),
            "personal_information": (
                "Date of Birth\n"
                "19-NOV-1996"
            ),
        })

        self.assertEqual(result["name"], "SURAJ U")

    def test_primary_phone_field_is_omitted_and_phone_list_is_kept(self):
        result = extract_structured_fields({
            "header": "Jane Doe\njane@example.com"
        })

        self.assertNotIn("phone_number", result)
        self.assertEqual(result["phone_numbers"], [])

    def test_education_table_is_extracted_from_column_headers(self):
        regions = [
            """--- PAGE 7 | REGION 2 ---
Year
Examinations Milestone
Board/University
Grade %
2015
M.Sc. (Comp. Sci.)
Dr. BAM University, Aurangabad
I Class - 61%
2007
B.Sc. (Comp. Sci.)
Dr. BAM University, Aurangabad
II Class - 59%"""
        ]

        sections = split_sections_from_regions(regions)
        fields = extract_structured_fields(sections)

        self.assertIn("M.Sc. (Comp. Sci.)", sections["education"])
        self.assertIn("B.Sc. (Comp. Sci.)", fields["education"])
        self.assertNotIn("Grade %", fields["education"])

    def test_educational_qualification_heading_populates_education(self):
        sections = split_sections_from_regions([
            """TECHNICAL SKILLS
Excel, MS Office, PowerPoint
EDUCATIONAL QUALIFICATION
• MBA with 73.7% (First Class) @ Christ College of Engineering and Technology
Puducherry
• B.A English @ Achariya Arts and Science College, Puducherry
EDUCATIONAL AWARDS AND ACHIEVEMENTS
Completed Course in Computer Application
EXPERIENCE
Junior HR Associate at Centurion Software Solutions"""
        ])
        fields = extract_structured_fields(sections)

        self.assertIn("MBA with 73.7%", fields["education"])
        self.assertIn("B.A English", fields["education"])
        self.assertNotIn("MBA", fields["technical_skills"])
        self.assertIn(
            "Completed Course in Computer Application",
            sections["achievements"],
        )
        self.assertIn("Junior HR Associate", fields["experience"])

    def test_experience_is_split_into_structured_work_experience_object(self):
        fields = extract_structured_fields({
            "experience": (
                "Software Engineer at Northwind Labs, Seattle, WA\n"
                "Jan 2022 - Present\n"
                "- Built and maintained REST APIs.\n"
                "- Improved deployment reliability.\n"
                "Team size: 8 engineers."
            )
        })

        self.assertEqual(fields["experience"].startswith("Software Engineer"), True)
        self.assertEqual(len(fields["work_experience"]), 1)
        record = fields["work_experience"][0]
        self.assertEqual(record["job_title"], "Software Engineer")
        self.assertEqual(record["company_name"], "Northwind Labs, Seattle, WA")
        self.assertNotIn("location", record)
        self.assertEqual(record["employment_dates"], "Jan 2022 - Present")
        self.assertIn("REST APIs", record["description"])
        self.assertIn("Team size", record["description"])
        self.assertNotIn("additional_details", record)

    def test_experience_duration_is_calculated_from_employment_dates(self):
        fields = extract_structured_fields({
            "experience": (
                "Software Engineer at Northwind Labs\n"
                "Jan 2020 - Jul 2022\n"
                "- Built internal services."
            )
        })

        self.assertEqual(fields["work_experience"][0]["duration"], 2.5)
        self.assertEqual(fields["total_experience"], 2.5)

    def test_total_experience_sums_calculated_work_durations(self):
        fields = extract_structured_fields({
            "experience": (
                "Senior Developer at Acme Inc\n"
                "2022 - Present\n"
                "- Led platform migration.\n\n"
                "Junior Developer at Example Corp\n"
                "2020 - 2022\n"
                "- Added automated tests."
            )
        })

        self.assertEqual(
            fields["total_experience"],
            round(sum(entry["duration"] for entry in fields["work_experience"]), 1),
        )

    def test_total_experience_is_zero_when_no_work_duration_is_calculated(self):
        fields = extract_structured_fields({"experience": "Software Engineer"})

        self.assertEqual(fields["total_experience"], 0)

    def test_present_employment_duration_uses_current_month(self):
        fields = extract_structured_fields({
            "experience": (
                "Software Engineer at Northwind Labs\n"
                "Jan 2020 - Present\n"
                "- Built internal services."
            )
        })

        months = (date.today().year - 2020) * 12 + date.today().month - 1
        self.assertEqual(
            fields["work_experience"][0]["duration"],
            round(months / 12, 1),
        )

    def test_unicode_bullet_and_additional_details_text_stays_in_description(self):
        fields = extract_structured_fields({
            "experience": (
                "Software Engineer at Northwind Labs\n"
                "Jan 2020 - Jul 2022\n"
                "◼ Built internal services.\n"
                "Additional Details:\n"
                "Team size: 8 engineers."
            )
        })

        record = fields["work_experience"][0]
        self.assertIn("Built internal services", record["description"])
        self.assertIn("Team size: 8 engineers", record["description"])
        self.assertNotIn("additional_details", record)

    def test_inline_additional_details_label_text_stays_in_description(self):
        fields = extract_structured_fields({
            "experience": (
                "Engineer at Example Labs\n"
                "2020 - 2022\n"
                "- Built APIs.\n"
                "Additional Details: Led a team of 5."
            )
        })

        record = fields["work_experience"][0]
        self.assertIn("Led a team of 5.", record["description"])
        self.assertNotIn("additional_details", record)

    def test_multiple_experiences_are_returned_as_separate_objects(self):
        fields = extract_structured_fields({
            "experience": (
                "Senior Developer at Acme Inc\n"
                "2022 - Present\n"
                "- Led platform migration.\n\n"
                "Junior Developer at Example Corp\n"
                "2020 - 2022\n"
                "- Added automated tests."
            )
        })

        self.assertEqual(len(fields["work_experience"]), 2)
        self.assertEqual(fields["work_experience"][0]["company_name"], "Acme Inc")
        self.assertEqual(fields["work_experience"][1]["company_name"], "Example Corp")
        self.assertIn("platform migration", fields["work_experience"][0]["description"])

    def test_company_and_location_following_role_are_detected_separately(self):
        fields = extract_structured_fields({
            "experience": (
                "Chief Technology Officer\n"
                "Denver, Colorado\n"
                "HealthTech Solutions, Inc.\n"
                "Jan 2019 - Present\n"
                "- Led a cross-functional engineering team."
            )
        })

        record = fields["work_experience"][0]
        self.assertEqual(record["job_title"], "Chief Technology Officer")
        self.assertEqual(
            record["company_name"],
            "HealthTech Solutions, Inc., Denver, Colorado",
        )
        self.assertNotIn("location", record)
        self.assertEqual(record["employment_dates"], "Jan 2019 - Present")

    def test_company_and_dates_before_role_stay_in_the_same_experience(self):
        fields = extract_structured_fields({
            "experience": (
                "Northwind Group\n"
                "May 2023 - Present\n"
                "Group - Chief Technology Officer\n"
                "◼ Led a cross-functional engineering team.\n"
                "Example Corp\n"
                "Apr 2022 - Feb 2023\n"
                "Chief Technology Officer\n"
                "◼ Drove product growth."
            )
        })

        self.assertEqual(len(fields["work_experience"]), 2)
        first, second = fields["work_experience"]
        self.assertEqual(first["company_name"], "Northwind Group")
        self.assertEqual(first["job_title"], "Group - Chief Technology Officer")
        self.assertEqual(first["employment_dates"], "May 2023 - Present")
        self.assertIsNotNone(first["duration"])
        self.assertEqual(second["company_name"], "Example Corp")
        self.assertEqual(second["job_title"], "Chief Technology Officer")

    def test_mojibake_bullets_keep_responsibilities_out_of_header_fields(self):
        fields = extract_structured_fields({
            "experience": (
                "aNumak & Company\n"
                "Feb 2020 - Apr 2022\n"
                "Chief Technology Officer\n"
                "??? Managed 100+ technical resources at aNumak & Company.\n"
                "??? Led the adoption of AI/ML for analytics."
            )
        })

        self.assertEqual(len(fields["work_experience"]), 1)
        record = fields["work_experience"][0]
        self.assertEqual(record["company_name"], "aNumak & Company")
        self.assertEqual(record["job_title"], "Chief Technology Officer")
        self.assertEqual(record["employment_dates"], "Feb 2020 - Apr 2022")
        self.assertIn("Managed 100+ technical resources", record["description"])
        self.assertIn("Led the adoption", record["description"])

    def test_company_then_date_then_role_keeps_wrapped_prior_detail_out(self):
        fields = extract_structured_fields({
            "experience": (
                "Northwind Group\n"
                "May 2023 - Present\n"
                "Group - Chief Technology Officer\n"
                "Managed platform operations.\n"
                "Example Corp\n"
                "Apr 2022 - Feb 2023\n"
                "Senior Project Manager\n"
                "Led a team of 12."
            )
        })

        first, second = fields["work_experience"]
        self.assertEqual(first["company_name"], "Northwind Group")
        self.assertEqual(first["employment_dates"], "May 2023 - Present")
        self.assertEqual(second["company_name"], "Example Corp")
        self.assertEqual(second["employment_dates"], "Apr 2022 - Feb 2023")
        self.assertEqual(second["job_title"], "Senior Project Manager")

    def test_flattened_experience_row_uses_role_company_location_and_dates(self):
        fields = extract_structured_fields({
            "experience": (
                "Lead Software Engineer\t01/2020 - 10/2023\n"
                "Google LLC\tAustin, Texas\n"
                "Architected a microservices platform."
            )
        })

        record = fields["work_experience"][0]
        self.assertEqual(record["job_title"], "Lead Software Engineer")
        self.assertEqual(record["company_name"], "Google LLC, Austin, Texas")
        self.assertNotIn("location", record)
        self.assertEqual(record["employment_dates"], "01/2020 - 10/2023")

    def test_wrapped_city_and_state_are_combined_into_company_field(self):
        fields = extract_structured_fields({
            "experience": (
                "Technology Project Volunteer\n"
                "01/2025 - 04/2025\n"
                "Tech Aid Worldwide\n"
                "San Francisco,\n"
                "California\n"
                "Led the technology team in setting up laptops."
            )
        })

        record = fields["work_experience"][0]
        self.assertEqual(
            record["company_name"],
            "Tech Aid Worldwide, San Francisco, California",
        )
        self.assertEqual(record["job_title"], "Technology Project Volunteer")

    def test_location_is_not_misclassified_as_company(self):
        fields = extract_structured_fields({
            "experience": (
                "Systems Analyst\n"
                "Houston, TX\n"
                "Sysco\n"
                "Aug 2020 - Sep 2023\n"
                "- Redesigned system architecture."
            )
        })

        record = fields["work_experience"][0]
        self.assertEqual(record["company_name"], "Sysco, Houston, TX")
        self.assertNotIn("location", record)

    def test_description_keeps_wrapped_lines_and_dates_out_of_description(self):
        fields = extract_structured_fields({
            "experience": (
                "Tech Organizer\t05/2025 - Present\n"
                "Nucleus Connect\tSan Jose, California\n"
                "Coordinated cloud workshops for 200 attendees, leading to improved\n"
                "participant confidence in technology utilization.\n"
                "Supported the backend setup using AWS.\n"
                "The 2024 migration informed the new workflow."
            )
        })

        record = fields["work_experience"][0]
        self.assertEqual(record["job_title"], "Tech Organizer")
        self.assertEqual(record["company_name"], "Nucleus Connect, San Jose, California")
        self.assertEqual(record["employment_dates"], "05/2025 - Present")
        self.assertIn(
            "improved participant confidence",
            record["description"],
        )
        self.assertIn("2024 migration", record["description"])
        self.assertNotIn("05/2025", record["description"])

    def test_description_year_is_not_used_as_employment_date(self):
        fields = extract_structured_fields({
            "experience": (
                "Software Engineer\n"
                "Northwind Labs\n"
                "- Improved the 2024 deployment process."
            )
        })
        self.assertEqual(fields["work_experience"][0]["employment_dates"], "")

    def test_page_artifacts_and_achievement_headers_do_not_become_company(self):
        fields = extract_structured_fields({
            "experience": (
                "Software Engineer\n"
                "Acme Labs\n"
                "2020 - 2022\n"
                "--- PAGE 2 ---\n"
                "KEY ACHIEVEMENTS\n"
                "- Reduced deployment time by 40%.\n"
                "1"
            )
        })

        self.assertEqual(len(fields["work_experience"]), 1)
        record = fields["work_experience"][0]
        self.assertEqual(record["job_title"], "Software Engineer")
        self.assertEqual(record["company_name"], "Acme Labs")
        self.assertNotIn("PAGE", record["company_name"])
        self.assertNotIn("ACHIEVEMENTS", record["job_title"])
        self.assertIn("Reduced deployment time", record["description"])

    def test_duplicate_experience_blocks_are_deduplicated(self):
        entry = (
            "Software Engineer at Acme Labs\n"
            "2020 - 2022\n"
            "- Built internal services."
        )
        fields = extract_structured_fields({
            "experience": f"{entry}\n\n{entry}"
        })
        self.assertEqual(len(fields["work_experience"]), 1)
        self.assertEqual(
            fields["work_experience"][0]["description"],
            "Built internal services.",
        )

    def test_description_only_or_page_number_blocks_are_not_emitted(self):
        fields = extract_structured_fields({
            "experience": (
                "Page 3\n"
                "Achieved a 25% increase in service reliability.\n\n"
                "Example Company"
            )
        })
        self.assertEqual(fields["work_experience"], [])

    def test_blank_lines_and_ocr_bullets_do_not_split_or_create_records(self):
        fields = extract_structured_fields({
            "experience": (
                "Data Integration Architect\n\n"
                "Cognizant & Mar 2019- Present Columbus, Ohio\n\n"
                "+ Designed and implemented ETL processes using PySpark,\n"
                "reducing data processing time by 40%.\n\n"
                "Senior ETL Developer\n\n"
                "Infosys & Feb 2016-Feb 2019 9 Columbus, Ohio\n\n"
                "° Implemented ETL processes for data integration projects."
            )
        })

        self.assertEqual(len(fields["work_experience"]), 2)
        first, second = fields["work_experience"]
        self.assertEqual(first["job_title"], "Data Integration Architect")
        self.assertEqual(first["company_name"], "Cognizant, Columbus, Ohio")
        self.assertEqual(first["employment_dates"], "Mar 2019- Present")
        self.assertIn("reducing data processing time", first["description"])
        self.assertEqual(second["job_title"], "Senior ETL Developer")
        self.assertEqual(second["company_name"], "Infosys, Columbus, Ohio")
        self.assertEqual(second["employment_dates"], "Feb 2016-Feb 2019")
        self.assertIn("Implemented ETL processes", second["description"])

    def test_ocr_location_noise_does_not_contaminate_job_title_or_company(self):
        fields = extract_structured_fields({
            "experience": (
                "Chief Technology Officer Dower, Colerade\n"
                "HealthTech Solutions, Inc. Jan 2019 - Present\n"
                "� Directed a cross-functional team of 50+."
            )
        })

        record = fields["work_experience"][0]
        self.assertEqual(record["job_title"], "Chief Technology Officer")
        self.assertEqual(record["company_name"], "HealthTech Solutions, Inc.")
        self.assertEqual(record["employment_dates"], "Jan 2019 - Present")

    def test_address_uses_full_resume_and_prefers_permanent_label(self):
        sections = {
            "header": (
                "Vilas S Khole\n"
                "vskhole@yahoo.com\n"
                "+91 855 182 6442"
            ),
            "experience": "Infotech, US",
            "achievements": "100% focus on his Job.",
            "personal_information": (
                "Present Address: 401 Tamkeen Towers, Al Khan Street, "
                "Sharjah (UAE)\n"
                "Permanent Address: G-401, Kubhera Vistas, "
                "Saravanampatti, Coimbatore 641035 [IN]"
            ),
        }

        fields = extract_structured_fields(sections)

        self.assertEqual(
            fields["address"],
            "G-401, Kubhera Vistas, Saravanampatti, "
            "Coimbatore 641035 [IN]",
        )
        self.assertEqual(fields["email"], "vskhole@yahoo.com")
        self.assertEqual(fields["phone_numbers"], ["+918551826442"])
        self.assertNotIn("phone_number", fields)


if __name__ == "__main__":
    unittest.main()
