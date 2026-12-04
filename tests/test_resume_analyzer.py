import unittest

from src.resume_parser.understanding.resume_analyzer import analyze_resume


class TestResumeAnalyzer(unittest.TestCase):

    def test_analyze_complete_resume(self):
        text = """
        JOHN DOE

        TECHNICAL SKILLS
        Python, Java, SQL, Django

        EDUCATION
        B.Tech in Computer Science
        ABC University
        CGPA: 8.5

        PROJECTS
        Developed a resume parser using Python.
        """

        result = analyze_resume(text)

        self.assertEqual(result.total_sections, 3)
        self.assertIn("technical_skills", result.sections)
        self.assertIn("education", result.sections)
        self.assertIn("projects", result.sections)

    def test_validation_results(self):
        text = """
        TECHNICAL SKILLS
        Python, Java, SQL

        EDUCATION
        B.Tech
        ABC University
        """

        result = analyze_resume(text)

        self.assertIn("technical_skills", result.validation)
        self.assertIn("education", result.validation)

    def test_analysis_returns_validation_without_confidence_score(self):
        text = """
        TECHNICAL SKILLS
        Python, Java, SQL
        """

        result = analyze_resume(text)

        validation = result.validation["technical_skills"]
        self.assertFalse(hasattr(validation, "confidence"))
        self.assertFalse(hasattr(result, "average_confidence"))

    def test_empty_resume(self):
        result = analyze_resume("")

        self.assertEqual(result.total_sections, 0)
        self.assertEqual(result.total_sections, 0)
        self.assertFalse(hasattr(result, "average_confidence"))

    def test_invalid_input(self):
        with self.assertRaises(TypeError):
            analyze_resume(None)


if __name__ == "__main__":
    unittest.main()
