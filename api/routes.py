"""
API Routes for TalentScout
Handles JD upload, parsing, candidate search, and export
"""

import logging
import io
import csv
import json
from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, Query, BackgroundTasks
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from utils.jd_parser import JDParser
from utils.candidate_engine import CandidateEngine
from utils.export_handler import ExportHandler
from models.schemas import JDAnalysis, CandidateSearchRequest, SearchSession

logger = logging.getLogger(__name__)
router = APIRouter()

# In-memory session store (use Redis in production)
sessions: dict[str, SearchSession] = {}

jd_parser = JDParser()
candidate_engine = CandidateEngine()
export_handler = ExportHandler()


class AnalyzeResponse(BaseModel):
    session_id: str
    analysis: dict
    message: str


@router.post("/analyze-jd", response_model=AnalyzeResponse)
async def analyze_jd(file: UploadFile = File(...)):
    """
    Upload and analyze a Job Description file (PDF, DOCX, TXT)
    Returns parsed JD data and creates a search session
    """
    logger.info(f"Received JD file: {file.filename}, type: {file.content_type}")

    # Validate file type
    allowed_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
        "text/plain",
        "application/octet-stream"
    ]
    file_ext = file.filename.lower().split(".")[-1] if file.filename else ""
    allowed_exts = ["pdf", "docx", "doc", "txt"]

    if file_ext not in allowed_exts:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Please upload PDF, DOCX, or TXT files."
        )

    try:
        content = await file.read()
        jd_text = jd_parser.extract_text(content, file_ext)

        if not jd_text or len(jd_text.strip()) < 50:
            raise HTTPException(status_code=400, detail="Could not extract meaningful text from the file.")

        # Parse JD
        analysis = jd_parser.parse(jd_text)
        logger.info(f"JD parsed successfully. Title: {analysis.job_title}")

        # Create search session
        import uuid
        session_id = str(uuid.uuid4())
        sessions[session_id] = SearchSession(
            session_id=session_id,
            analysis=analysis,
            candidates=[],
            total_fetched=0,
            page=0
        )

        return AnalyzeResponse(
            session_id=session_id,
            analysis=analysis.dict(),
            message=f"JD analyzed successfully. Found {len(analysis.skills)} skills, ready to search candidates."
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing JD: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


@router.get("/search-candidates")
async def search_candidates(
    session_id: str = Query(...),
    batch_size: int = Query(default=500, le=500)
):
    """
    Search for candidates matching the JD requirements.
    Supports pagination — each call fetches the next batch.
    """
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found. Please re-upload the JD.")

    session = sessions[session_id]
    logger.info(f"Fetching batch {session.page + 1} for session {session_id}")

    try:
        new_candidates = candidate_engine.search(
            analysis=session.analysis,
            page=session.page,
            batch_size=batch_size
        )

        # Deduplicate
        existing_urls = {c["linkedin_url"] for c in session.candidates}
        unique_new = [c for c in new_candidates if c["linkedin_url"] not in existing_urls]

        session.candidates.extend(unique_new)
        session.total_fetched += len(unique_new)
        session.page += 1

        logger.info(f"Session {session_id}: total candidates = {session.total_fetched}")

        return {
            "session_id": session_id,
            "batch": unique_new,
            "batch_count": len(unique_new),
            "total_fetched": session.total_fetched,
            "page": session.page,
            "has_more": True  # Always true — infinite scroll supported
        }

    except Exception as e:
        logger.error(f"Search error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/export")
async def export_candidates(
    session_id: str = Query(...),
    format: str = Query(default="xlsx", pattern="^(xlsx|csv)$")
):
    """Export all fetched candidates to Excel or CSV"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found.")

    session = sessions[session_id]
    if not session.candidates:
        raise HTTPException(status_code=400, detail="No candidates to export.")

    try:
        if format == "xlsx":
            buffer = export_handler.to_excel(session.candidates, session.analysis)
            media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            filename = f"candidates_{session_id[:8]}.xlsx"
        else:
            buffer = export_handler.to_csv(session.candidates)
            media_type = "text/csv"
            filename = f"candidates_{session_id[:8]}.csv"

        return StreamingResponse(
            io.BytesIO(buffer),
            media_type=media_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )

    except Exception as e:
        logger.error(f"Export error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")


@router.get("/session/{session_id}")
async def get_session(session_id: str):
    """Get current session state"""
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found.")

    session = sessions[session_id]
    return {
        "session_id": session_id,
        "analysis": session.analysis.dict(),
        "total_fetched": session.total_fetched,
        "page": session.page
    }


@router.delete("/session/{session_id}")
async def clear_session(session_id: str):
    """Clear a session"""
    if session_id in sessions:
        del sessions[session_id]
    return {"message": "Session cleared"}
