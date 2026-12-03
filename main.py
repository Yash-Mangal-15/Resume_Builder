from datetime import datetime
from pathlib import Path
import re
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agents import CoverLetterAgent, ResumeAgent
from utils import build_pdf_bytes, build_word_bytes

load_dotenv(override=True)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title="Resume and Cover Letter Writer")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class GenerateRequest(BaseModel):
    name: str = Field(..., min_length=1)
    email: str = Field(..., min_length=1)
    website: str = ""
    phone: str = ""
    work_experience: str = Field(..., min_length=1)
    education: str = Field(..., min_length=1)
    skills: str = Field(..., min_length=1)
    job_description: str = Field(..., min_length=1)
    generate_resume: bool = True
    generate_cover_letter: bool = False


class ExportRequest(BaseModel):
    content: str = Field(..., min_length=1)
    doc_type: str = Field("resume", pattern="^(resume|cover_letter)$")


def _safe_filename(prefix: str, ext: str) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    clean_prefix = re.sub(r"[^a-zA-Z0-9_-]", "", prefix) or "document"
    return f"{clean_prefix}_{timestamp}.{ext}"


def _export_response(content: str, prefix: str, ext: str, media_type: str, builder) -> Response:
    data = builder(content)
    filename = _safe_filename(prefix, ext)
    return Response(
        content=data,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/generate")
async def generate_documents(payload: GenerateRequest) -> dict:
    if not payload.generate_resume and not payload.generate_cover_letter:
        raise HTTPException(
            status_code=400,
            detail="Select at least one output: Resume or Cover Letter.",
        )

    agent_kwargs = {
        "name": payload.name.strip(),
        "email": payload.email.strip(),
        "website": payload.website.strip(),
        "phone": payload.phone.strip(),
        "work_experience": payload.work_experience.strip(),
        "education": payload.education.strip(),
        "skills": payload.skills.strip(),
        "job_description": payload.job_description.strip(),
    }

    result: dict[str, str | None] = {"resume": None, "cover_letter": None}

    try:
        if payload.generate_resume:
            resume_agent = ResumeAgent(**agent_kwargs)
            result["resume"] = await run_in_threadpool(resume_agent.generate_resume)

        if payload.generate_cover_letter:
            cover_letter_agent = CoverLetterAgent(**agent_kwargs)
            result["cover_letter"] = await run_in_threadpool(
                cover_letter_agent.generate_cover_letter
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Generation failed: {type(exc).__name__}",
        ) from exc

    return result


@app.post("/api/export/docx")
async def export_docx(payload: ExportRequest) -> Response:
    return _export_response(
        content=payload.content,
        prefix=payload.doc_type,
        ext="docx",
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        builder=build_word_bytes,
    )


@app.post("/api/export/pdf")
async def export_pdf(payload: ExportRequest) -> Response:
    return _export_response(
        content=payload.content,
        prefix=payload.doc_type,
        ext="pdf",
        media_type="application/pdf",
        builder=lambda text: build_pdf_bytes(text, one_page=True, doc_type=payload.doc_type),
    )
