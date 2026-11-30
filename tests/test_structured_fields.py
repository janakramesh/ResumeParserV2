import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from resume_parser.understanding.section_splitter import split_sections_from_regions
from resume_parser.understanding.structured_fields import extract_structured_fields


class TestStructuredFields(unittest.TestCase):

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
