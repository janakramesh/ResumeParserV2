
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_PATH = PROJECT_ROOT / "src"

sys.path.insert(0, str(SRC_PATH))

from resume_parser.understanding.section_splitter import split_sections


class TestSectionSplitter(unittest.TestCase):

    def test_basic_section_splitting(self):

        text = """
JANAK RAMESH

TECHNICAL SKILLS
Python, Java, Django

EDUCATION
B.Tech Computer Science

PROJECTS
Resume Parser
"""

        result = split_sections(text)

        self.assertEqual(
            result["technical_skills"],
            "Python, Java, Django"
        )

        self.assertEqual(
            result["education"],
            "B.Tech Computer Science"
        )

        self.assertEqual(
            result["projects"],
            "Resume Parser"
        )

        self.assertEqual(result["header"], "JANAK RAMESH")

    def test_multiple_lines_in_section(self):

        text = """
EDUCATION
B.Tech Computer Science
ABC University
2022 - 2026
"""

        result = split_sections(text)

        self.assertEqual(
            result["education"],
            "B.Tech Computer Science\nABC University\n2022 - 2026"
        )

    def test_repeated_sections(self):

        text = """
PROJECTS
Resume Parser

EDUCATION
B.Tech Computer Science

PROJECTS
Student Management System
"""

        result = split_sections(text)

        self.assertIn("Resume Parser", result["projects"])
        self.assertIn("Student Management System", result["projects"])

    def test_empty_sections(self):

        text = """
EDUCATION

PROJECTS
Resume Parser
"""

        result = split_sections(text)

        self.assertIn("education", result)
        self.assertEqual(result["education"], "")

        self.assertEqual(result["projects"], "Resume Parser")

    def test_content_before_first_heading(self):

        text = """
John Doe
Python Developer
john@example.com

EDUCATION
B.Tech
"""

        result = split_sections(text)

        self.assertIn("John Doe", result["header"])
        self.assertIn("Python Developer", result["header"])

    def test_empty_input(self):

        self.assertEqual(split_sections(""), {})
        self.assertEqual(split_sections("   \n  "), {})

    def test_invalid_input(self):

        with self.assertRaises(TypeError):
            split_sections(None)

        with self.assertRaises(TypeError):
            split_sections(123)

    def test_unknown_heading_is_preserved(self):

        text = """
MY CUSTOM SECTION
Some important information

EDUCATION
B.Tech
"""

        result = split_sections(text)

        self.assertIn(
            "MY CUSTOM SECTION",
            result["header"]
        )

        self.assertIn(
            "Some important information",
            result["header"]
        )

    def test_heading_case_variations(self):

        text = """
technical skills
Python, Java

EDUCATION:
B.Tech
"""

        result = split_sections(text)

        self.assertEqual(
            result["technical_skills"],
            "Python, Java"
        )

        self.assertEqual(
            result["education"],
            "B.Tech"
        )

    def test_non_experience_sections_end_experience_content(self):
        text = """
EXPERIENCE
Software Engineer
Built reliable services.

KEY ACHIEVEMENTS
Improved performance by 30%.

TRAINING / COURSES
Cloud Architecture
"""

        result = split_sections(text)

        self.assertEqual(
            result["experience"],
            "Software Engineer\nBuilt reliable services.",
        )
        self.assertEqual(
            result["achievements"],
            "Improved performance by 30%.",
        )
        self.assertEqual(
            result["certifications"],
            "Cloud Architecture",
        )

    def test_experience_trims_only_trailing_document_artifacts(self):
        text = """
EXPERIENCE
Software Engineer
Built reliable services.
Worked across www.example.com.
www.enhancv.com
Powered by
--- PAGE 2 ---
"""

        result = split_sections(text)

        self.assertEqual(
            result["experience"],
            "Software Engineer\nBuilt reliable services.\n"
            "Worked across www.example.com.",
        )

    def test_training_tail_without_job_details_is_not_experience(self):
        text = """
EXPERIENCE
Software Engineer
Built reliable services.
TRAINING and INTERNSHIP
• Python Full Stack Development with Data Science training at PySpiders
• Automation Using n8n and AI Tools at MSquare Automations
1
"""

        result = split_sections(text)

        self.assertEqual(
            result["experience"],
            "Software Engineer\nBuilt reliable services.",
        )

    def test_pipe_delimited_single_line_resume_splits_at_headings(self):
        text = (
            "SAIKUMAR SINGAMSETTY | E-Mail: saikumar@example.com | "
            "Mobile: +91-9000000000 | Skills: Python, SQL | "
            "Objective | Seeking a Business Analyst role. | "
            "Academic Record | B.Tech, Lovely Professional University | "
            "Projects | Customer Analytics project | "
            "Professional Experience | Business Analyst at Focify Solutions"
        )

        result = split_sections(text)

        self.assertIn("SAIKUMAR SINGAMSETTY", result["header"])
        self.assertIn("Python, SQL", result["technical_skills"])
        self.assertIn("Seeking a Business Analyst role", result["objective"])
        self.assertIn("B.Tech", result["education"])
        self.assertIn("Customer Analytics project", result["projects"])
        self.assertIn("Business Analyst at Focify Solutions", result["experience"])

    def test_single_line_with_unrecognized_pipe_text_is_preserved(self):
        text = "Candidate | Has strong communication skills | Based in Seattle"

        result = split_sections(text)

        self.assertEqual(result["header"], text)

    def test_decorated_resume_heading_aliases_split_sections(self):
        text = """SYNOPSIS
Business Analyst with three years of experience.
 Core competencies include:
Agile, SQL, UAT.
TECHNICAL PROFICIENCY MATRIX
Jira, Bugzilla, MySQL.
CERTIFICATIONS
Azure Fundamentals.
EDUCATION/CREDENTIALS
Bachelor of Engineering.
CAREER CONTOUR
Organized an annual event.
PROJECT CONTOUR
Business Analyst, Company A, 2021-present.
PROJECT RESPONSIBILITIES
Managed UAT and stakeholder communications.
PERSONAL DOSSIER
Languages: English, Hindi.
"""

        result = split_sections(text)

        self.assertIn("Business Analyst with three years", result["summary"])
        self.assertIn("Agile, SQL, UAT.", result["technical_skills"])
        self.assertIn("Jira, Bugzilla, MySQL.", result["technical_skills"])
        self.assertIn("Azure Fundamentals.", result["certifications"])
        self.assertIn("Bachelor of Engineering.", result["education"])
        self.assertIn("Organized an annual event.", result["achievements"])
        self.assertIn("Business Analyst, Company A", result["experience"])
        self.assertIn(
            "Managed UAT and stakeholder communications.",
            result["experience"],
        )
        self.assertIn("Languages: English, Hindi.", result["personal_information"])

    def test_internship_with_role_and_dates_stays_in_experience(self):
        text = """
EXPERIENCE
Software Engineer
Built reliable services.
TRAINING and INTERNSHIP
Software Engineering Intern
Acme
2024
Improved test coverage.
"""

        result = split_sections(text)

        self.assertIn("Software Engineering Intern", result["experience"])
        self.assertIn("Improved test coverage.", result["experience"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
