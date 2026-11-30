from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from web_app.backend.parser_service import (
    ResumeServiceError,
    parse_resume_upload,
    save_candidate,
)
from web_app.backend.schemas import CandidateSaveRequest, CandidateSaveResponse

BASE_DIR = Path(__file__).resolve().parents[1]
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="Resume Parser V2")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/parse-resume")
async def parse_resume(file: UploadFile = File(...)):
    try:
        content = await file.read()
        return parse_resume_upload(file.filename or "", content)
    except ResumeServiceError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message)
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred while parsing the resume.",
        )


@app.post("/api/save-candidate", response_model=CandidateSaveResponse)
def save_candidate_endpoint(candidate: CandidateSaveRequest):
    try:
        return save_candidate(candidate.model_dump())
    except ResumeServiceError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message)
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="The candidate record could not be saved.",
        )


app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/", include_in_schema=False)
def frontend():
    return FileResponse(FRONTEND_DIR / "index.html")
