import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pymupdf
from docx import Document
from fastapi.testclient import TestClient

from web_app.backend.main import app


class WebAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_endpoint(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_successful_pdf_upload(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            pdf_path = Path(temp_dir) / "sample.pdf"
            document = pymupdf.open()
            page = document.new_page()
            page.insert_text((72, 72), "Jane Doe\njane@example.com\nPython Developer")
            document.save(pdf_path)
            document.close()

            response = self.client.post(
                "/api/parse-resume",
                files={"file": ("sample.pdf", pdf_path.read_bytes(), "application/pdf")},
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["file_name"], "sample.pdf")
        self.assertIn("file_type", data)

    def test_successful_docx_upload(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            docx_path = Path(temp_dir) / "sample.docx"
            document = Document()
            document.add_heading("Alex Smith", 0)
            document.add_paragraph("alex@example.com")
            document.add_paragraph("TECHNICAL SKILLS")
            document.add_paragraph("Python, FastAPI")
            document.save(docx_path)

            response = self.client.post(
                "/api/parse-resume",
                files={
                    "file": (
                        "sample.docx",
                        docx_path.read_bytes(),
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    )
                },
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["file_name"], "sample.docx")
        self.assertEqual(data["file_type"], "DOCX")

    def test_invalid_extension_is_rejected(self):
        response = self.client.post(
            "/api/parse-resume",
            files={"file": ("resume.txt", b"not a resume", "text/plain")},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Unsupported", response.json()["detail"])

    def test_corrupted_pdf_is_rejected(self):
        response = self.client.post(
            "/api/parse-resume",
            files={"file": ("corrupted.pdf", b"not a pdf", "application/pdf")},
        )
        self.assertIn(response.status_code, (422, 400))

    def test_save_candidate_generates_unique_ids(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch(
                "web_app.backend.parser_service.PROJECT_ROOT",
                Path(temp_dir),
            ):
                first = self.client.post(
                    "/api/save-candidate",
                    json={
                        "file_name": "resume.pdf",
                        "name": "Jane Doe",
                        "phone_numbers": ["+919400738640"],
                        "email": "jane@example.com",
                        "education": "",
                        "technical_skills": "Python",
                        "experience": "",
                    },
                )
                second = self.client.post(
                    "/api/save-candidate",
                    json={
                        "file_name": "resume.pdf",
                        "name": "Jane Doe",
                        "phone_numbers": [],
                    },
                )

            self.assertEqual(first.status_code, 200)
            self.assertEqual(second.status_code, 200)
            first_id = first.json()["candidate_id"]
            second_id = second.json()["candidate_id"]
            self.assertNotEqual(first_id, second_id)

    def test_save_candidate_missing_fields_are_accepted(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch(
                "web_app.backend.parser_service.PROJECT_ROOT",
                Path(temp_dir),
            ):
                response = self.client.post(
                    "/api/save-candidate",
                    json={"file_name": "resume.docx"},
                )

        self.assertEqual(response.status_code, 200)
        self.assertIn("candidate_id", response.json())


if __name__ == "__main__":
    unittest.main()
