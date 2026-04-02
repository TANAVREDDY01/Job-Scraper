"""
Export Handler
Generates Excel (.xlsx) and CSV downloads from candidate data
"""

import io
import csv
import logging
from typing import List, Dict, Any
from models.schemas import JDAnalysis

logger = logging.getLogger(__name__)

COLUMNS = [
    "full_name", "email", "phone", "experience_years", "current_company",
    "skills", "education", "location", "linkedin_url", "match_score",
    "headline", "summary"
]

COLUMN_HEADERS = {
    "full_name": "Full Name",
    "email": "Email",
    "phone": "Phone",
    "experience_years": "Experience",
    "current_company": "Current Company",
    "skills": "Skills",
    "education": "Education",
    "location": "Location",
    "linkedin_url": "LinkedIn URL",
    "match_score": "Match Score (%)",
    "headline": "Headline",
    "summary": "Summary",
}


class ExportHandler:
    """Handles Excel and CSV export of candidate data"""

    def to_excel(self, candidates: List[Dict[str, Any]], analysis: JDAnalysis) -> bytes:
        """Export candidates to Excel with formatted styling"""
        try:
            import openpyxl
            from openpyxl.styles import (
                Font, PatternFill, Alignment, Border, Side
            )
            from openpyxl.utils import get_column_letter
        except ImportError:
            raise RuntimeError("openpyxl not installed. Run: pip install openpyxl")

        wb = openpyxl.Workbook()

        # ── Sheet 1: Candidates ─────────────────────────────────────────────
        ws = wb.active
        ws.title = "Candidates"

        # Header styles
        header_fill = PatternFill("solid", fgColor="0F172A")  # Dark navy
        header_font = Font(bold=True, color="FFFFFF", size=11, name="Calibri")
        alt_fill = PatternFill("solid", fgColor="F8FAFC")
        border = Border(
            bottom=Side(style="thin", color="E2E8F0"),
            right=Side(style="thin", color="E2E8F0")
        )

        headers = [COLUMN_HEADERS[c] for c in COLUMNS]

        # Write headers
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = border

        ws.row_dimensions[1].height = 30

        # Write data rows
        for row_idx, candidate in enumerate(candidates, 2):
            fill = PatternFill("solid", fgColor="FFFFFF") if row_idx % 2 == 0 else alt_fill

            for col_idx, col in enumerate(COLUMNS, 1):
                value = candidate.get(col, "")
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.fill = fill
                cell.alignment = Alignment(vertical="center", wrap_text=True)
                cell.border = border

                # Color-code match score
                if col == "match_score":
                    score = int(value) if str(value).isdigit() else 0
                    if score >= 80:
                        cell.font = Font(color="166534", bold=True, name="Calibri")
                    elif score >= 60:
                        cell.font = Font(color="854D0E", name="Calibri")
                    else:
                        cell.font = Font(color="991B1B", name="Calibri")
                elif col == "linkedin_url":
                    cell.font = Font(color="1D4ED8", underline="single", name="Calibri")
                else:
                    cell.font = Font(name="Calibri", size=10)

            ws.row_dimensions[row_idx].height = 20

        # Column widths
        col_widths = {
            "full_name": 20, "email": 28, "phone": 16, "experience_years": 12,
            "current_company": 22, "skills": 40, "education": 30, "location": 20,
            "linkedin_url": 35, "match_score": 14, "headline": 45, "summary": 55
        }
        for col_idx, col in enumerate(COLUMNS, 1):
            ws.column_dimensions[get_column_letter(col_idx)].width = col_widths.get(col, 18)

        # Freeze header row
        ws.freeze_panes = "A2"

        # Auto-filter
        ws.auto_filter.ref = f"A1:{get_column_letter(len(COLUMNS))}1"

        # ── Sheet 2: JD Summary ─────────────────────────────────────────────
        ws2 = wb.create_sheet(title="JD Summary")
        ws2.column_dimensions["A"].width = 22
        ws2.column_dimensions["B"].width = 60

        summary_data = [
            ("Job Title", analysis.job_title),
            ("Required Experience", analysis.experience_years or "Not specified"),
            ("Location", analysis.location or "Not specified"),
            ("Education", analysis.education or "Not specified"),
            ("Employment Type", analysis.employment_type or "Full-Time"),
            ("Industry", analysis.industry or "Technology"),
            ("Key Skills", ", ".join(analysis.skills[:15])),
            ("Keywords", ", ".join(analysis.keywords[:15])),
            ("Total Candidates Found", str(len(candidates))),
        ]

        title_font = Font(bold=True, size=14, color="0F172A", name="Calibri")
        ws2.cell(row=1, column=1, value="📋 JD Analysis Summary").font = title_font
        ws2.merge_cells("A1:B1")

        for i, (key, val) in enumerate(summary_data, 3):
            ws2.cell(row=i, column=1, value=key).font = Font(bold=True, name="Calibri")
            ws2.cell(row=i, column=2, value=val).font = Font(name="Calibri")

        # Save
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return buf.read()

    def to_csv(self, candidates: List[Dict[str, Any]]) -> bytes:
        """Export candidates to CSV"""
        buf = io.StringIO()
        writer = csv.DictWriter(
            buf,
            fieldnames=COLUMNS,
            extrasaction="ignore"
        )

        # Write header with friendly names
        writer.writerow(COLUMN_HEADERS)
        writer.writerows(candidates)

        return buf.getvalue().encode("utf-8-sig")  # BOM for Excel compatibility
