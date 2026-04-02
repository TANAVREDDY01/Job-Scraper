"""
Pydantic schemas for TalentScout
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel


class JDAnalysis(BaseModel):
    job_title: str = ""
    skills: List[str] = []
    experience_years: Optional[str] = None
    location: Optional[str] = None
    education: Optional[str] = None
    keywords: List[str] = []
    industry: Optional[str] = None
    employment_type: Optional[str] = None
    raw_text: str = ""
    summary: str = ""


class Candidate(BaseModel):
    full_name: str
    email: str
    phone: str
    experience_years: str
    current_company: str
    skills: str
    education: str
    location: str
    linkedin_url: str
    match_score: int
    headline: str
    summary: str


class SearchSession(BaseModel):
    session_id: str
    analysis: JDAnalysis
    candidates: List[Dict[str, Any]] = []
    total_fetched: int = 0
    page: int = 0


class CandidateSearchRequest(BaseModel):
    session_id: str
    batch_size: int = 500
