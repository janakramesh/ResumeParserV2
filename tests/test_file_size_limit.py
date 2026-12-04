import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.resume_parser.ingestion.file_scanner import (
    MAX_FILE_SIZE_BYTES,
    scan_resume_folder,
)


class FileSizeLimitTests(unittest.TestCase):
    def test_file_over_5_mib_is_skipped_before_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            oversized = Path(folder) / "large.pdf"
            oversized.write_bytes(b"x" * (MAX_FILE_SIZE_BYTES + 1))

            with patch(
                "src.resume_parser.ingestion.file_scanner.validate_pdf"
            ) as validate_pdf:
                report = scan_resume_folder(Path(folder))

            self.assertEqual(report.valid_files, [])
            self.assertEqual(
                report.skipped_files,
                [("large.pdf", "File exceeds the 5 MB size limit")],
            )
            validate_pdf.assert_not_called()

    def test_file_at_5_mib_is_allowed_for_validation(self):
        with tempfile.TemporaryDirectory() as folder:
            exact_limit = Path(folder) / "limit.pdf"
            exact_limit.write_bytes(b"x" * MAX_FILE_SIZE_BYTES)

            with patch(
                "src.resume_parser.ingestion.file_scanner.validate_pdf",
                return_value=True,
            ) as validate_pdf:
                report = scan_resume_folder(Path(folder))

            self.assertEqual(len(report.valid_files), 1)
            self.assertEqual(report.valid_files[0].path.name, "limit.pdf")
            self.assertEqual(report.skipped_files, [])
            validate_pdf.assert_called_once_with(exact_limit)


if __name__ == "__main__":
    unittest.main()
