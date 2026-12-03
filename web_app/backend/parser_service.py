import re
import tempfile
import uuid
from pathlib import Path

from src.resume_parser.extraction_engine import ResumeExtractionEngine
from src.resume_parser.ingestion.file_scanner import scan_resume_folder

MAX_UPLOAD_SIZE = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ResumeServiceError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _safe_filename(filename: str, extension: str) -> str:
    stem = Path(filename).stem
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("_")
    if not stem:
        stem = "resume"
    return f"{stem[:100]}_{uuid.uuid4().hex}{extension}"


def _close_engine_handlers(engine: ResumeExtractionEngine) -> None:
    for handler in engine.logger.handlers:
        handler.close()
    engine.logger.handlers.clear()


def parse_resume_upload(filename: str, content: bytes) -> dict:
    if not filename:
        raise ResumeServiceError("A resume filename is required.")

    if not content:
        raise ResumeServiceError("The uploaded file is empty.")

    if len(content) > MAX_UPLOAD_SIZE:
        raise ResumeServiceError("The uploaded resume exceeds the 10 MB size limit.")

    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ResumeServiceError(
            "Unsupported file format. Upload a PDF, DOCX, or image resume."
        )

    with tempfile.TemporaryDirectory(prefix="resume_parser_upload_") as temp_dir:
        temp_path = Path(temp_dir)
        resume_path = temp_path / _safe_filename(filename, extension)
        resume_path.write_bytes(content)

        try:
            report = scan_resume_folder(temp_path)
        except Exception:
            raise ResumeServiceError("The uploaded resume could not be validated.")

        if not report.valid_files:
            reason = report.skipped_files[0][1] if report.skipped_files else "Invalid resume"
            if reason == "Invalid or corrupted file":
                raise ResumeServiceError("The uploaded resume is corrupted or invalid.", 422)
            raise ResumeServiceError(reason, 422)

        output_folder = temp_path / "output"
        engine = ResumeExtractionEngine(
            resume_folder=temp_path,
            output_folder=output_folder,
        )
        try:
            result = engine.process_resume(report.valid_files[0])
        finally:
            _close_engine_handlers(engine)

        if not result.successful:
            error = result.error or "Resume parsing failed"
            if "Password-protected PDF" in error:
                raise ResumeServiceError(
                    "Password-protected PDFs are not supported.",
                    422,
                )
            raise ResumeServiceError("The resume could not be parsed.", 422)

        if not result.structured_output_path:
            raise ResumeServiceError(
                "The resume was extracted, but structured data could not be generated.",
                422,
            )

        import json

        structured = json.loads(
            Path(result.structured_output_path).read_text(encoding="utf-8")
        )
        structured["file_name"] = Path(filename).name
        return structured


def save_candidate(candidate: dict) -> dict:
    storage_folder = PROJECT_ROOT / "web_app" / "storage" / "candidates"
    storage_folder.mkdir(parents=True, exist_ok=True)

    for _ in range(20):
        candidate_id = uuid.uuid4().hex
        candidate_path = storage_folder / f"candidate_{candidate_id}.json"
        try:
            record = {
                "candidate_id": candidate_id,
                "original_filename": candidate.get("file_name", ""),
                "name": candidate.get("name", ""),
                "phone_numbers": candidate.get("phone_numbers", []),
                "address": candidate.get("address", ""),
                "email": candidate.get("email", ""),
                "github": candidate.get("github", ""),
                "linkedin": candidate.get("linkedin", ""),
                "education": candidate.get("education", ""),
                "technical_skills": candidate.get("technical_skills", ""),
                "experience": candidate.get("experience", ""),
                "work_experience": candidate.get("work_experience", []),
                "total_experience": candidate.get("total_experience"),
                "extraction_metadata": candidate.get("extraction_metadata", {}),
            }
            with candidate_path.open("x", encoding="utf-8") as file:
                import json

                json.dump(record, file, indent=4, ensure_ascii=False)
            return {
                "success": True,
                "candidate_id": candidate_id,
            }
        except FileExistsError:
            continue

    raise ResumeServiceError(
        "Could not generate a unique candidate identifier.",
        500,
    )
