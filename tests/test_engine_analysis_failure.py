import logging
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from src.resume_parser.extraction_engine import ResumeExtractionEngine
from src.resume_parser.extractors.pdf_extractor import PDFExtractionResult


class TestEngineAnalysisFailure(unittest.TestCase):
    def test_analysis_failure_is_partial_and_not_successful(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            resume_path = root / "resume.pdf"
            resume_path.write_bytes(b"placeholder")
            logger = logging.getLogger(f"test_resume_parser_{id(self)}")
            logger.handlers.clear()

            extraction = PDFExtractionResult(
                file_name=resume_path.name,
                extracted_text="A readable resume with extracted content.",
                total_pages=1,
                successful=True,
            )

            with patch(
                "src.resume_parser.extraction_engine.setup_logger",
                return_value=logger,
            ), patch(
                "src.resume_parser.extraction_engine.extract_pdf_text",
                return_value=extraction,
            ), patch(
                "src.resume_parser.extraction_engine.analyze_resume",
                side_effect=RuntimeError("analysis unavailable"),
            ):
                engine = ResumeExtractionEngine(root, root / "output")
                result = engine.process_resume(
                    SimpleNamespace(path=resume_path, file_type="PDF")
                )

            self.assertFalse(result.successful)
            self.assertEqual(result.analysis_error, "analysis unavailable")
            self.assertEqual(result.error, "")
            self.assertEqual(result.extracted_characters, len(extraction.extracted_text))
            self.assertTrue(Path(result.output_path).is_file())
            self.assertEqual(
                len(list((root / "output" / "raw").glob("resume__PDF__*.txt"))),
                1,
            )
            self.assertEqual(result.structured_output_path, "")

    def test_changed_resume_with_same_filename_gets_separate_outputs(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            resume_path = root / "resume.pdf"
            logger = logging.getLogger(f"test_resume_parser_{id(self)}")
            logger.handlers.clear()
            extraction_results = [
                PDFExtractionResult(
                    file_name=resume_path.name,
                    extracted_text=text,
                    total_pages=1,
                    successful=True,
                )
                for text in ("First resume content", "Updated resume content")
            ]

            with patch(
                "src.resume_parser.extraction_engine.setup_logger",
                return_value=logger,
            ), patch(
                "src.resume_parser.extraction_engine.extract_pdf_text",
                side_effect=extraction_results,
            ), patch(
                "src.resume_parser.extraction_engine.analyze_resume",
                return_value=SimpleNamespace(
                    sections={}, validation={}, total_sections=0,
                ),
            ), patch(
                "src.resume_parser.extraction_engine.extract_structured_fields",
                return_value={},
            ), patch(
                "src.resume_parser.extraction_engine.save_parsed_resume",
                return_value=1,
            ):
                engine = ResumeExtractionEngine(root, root / "output")
                resume_path.write_bytes(b"first version")
                first_result = engine.process_resume(
                    SimpleNamespace(path=resume_path, file_type="PDF")
                )
                resume_path.write_bytes(b"updated version")
                second_result = engine.process_resume(
                    SimpleNamespace(path=resume_path, file_type="PDF")
                )

            first_output = Path(first_result.output_path)
            second_output = Path(second_result.output_path)
            self.assertTrue(first_result.successful)
            self.assertTrue(second_result.successful)
            self.assertNotEqual(first_output, second_output)
            self.assertEqual(first_output.read_text(encoding="utf-8"), "First resume content")
            self.assertEqual(second_output.read_text(encoding="utf-8"), "Updated resume content")


if __name__ == "__main__":
    unittest.main()
