"""Resume text extraction (.pdf, .docx, .txt, .md) and structured section splitting."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import Path

ALLOWED_RESUME_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
MAX_RESUME_BYTES = 5 * 1024 * 1024  # 5 MB

_SECTION_HEADERS = {
    "education": re.compile(r"^\s*(education|academic\s+background)\s*:?\s*$", re.IGNORECASE),
    "skills": re.compile(r"^\s*(technical\s+skills|skills|technologies|core\s+competencies)\s*:?\s*$", re.IGNORECASE),
    "projects": re.compile(r"^\s*(projects|key\s+projects|academic\s+projects)\s*:?\s*$", re.IGNORECASE),
    "experience": re.compile(r"^\s*(experience|work\s+experience|internships?)\s*:?\s*$", re.IGNORECASE),
    "certifications": re.compile(r"^\s*(certifications?|certificates?|courses?|licenses?)\s*:?\s*$", re.IGNORECASE),
}


@dataclass
class ExtractedResume:
    filename: str
    text: str
    education: str
    skills: list[str]
    projects: list[str]
    experience: list[str]
    certifications: list[str]


def extract_text_from_bytes(filename: str, content: bytes) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_RESUME_EXTENSIONS:
        raise ValueError(
            f"Unsupported resume file type '{ext or 'unknown'}'. Allowed: {', '.join(sorted(ALLOWED_RESUME_EXTENSIONS))}."
        )
    if len(content) == 0:
        raise ValueError("Uploaded resume file is empty.")
    if len(content) > MAX_RESUME_BYTES:
        raise ValueError("Uploaded resume exceeds 5 MB limit.")

    if ext in {".txt", ".md"}:
        text = content.decode("utf-8", errors="replace").strip()
    elif ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(content))
        pages = [(p.extract_text() or "").strip() for p in reader.pages]
        text = "\n".join(p for p in pages if p).strip()
    elif ext == ".docx":
        from docx import Document

        doc = Document(io.BytesIO(content))
        lines = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_txt:
                    lines.append(row_txt)
        text = "\n".join(lines).strip()
    else:
        text = ""

    if not text:
        raise ValueError("Could not extract readable text from the uploaded resume.")
    return text


def structure_resume_text(filename: str, text: str) -> ExtractedResume:
    buckets: dict[str, list[str]] = {
        "education": [],
        "skills": [],
        "projects": [],
        "experience": [],
        "certifications": [],
    }
    current_section: str | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip().lstrip("•-* ").strip()
        if not line:
            continue

        matched_header = None
        for sec, pattern in _SECTION_HEADERS.items():
            if pattern.match(line):
                matched_header = sec
                break
        if matched_header:
            current_section = matched_header
            continue

        # Handle inline "Skills: Python, FastAPI" lines
        inline_handled = False
        for sec in ("skills", "projects", "experience", "certifications", "education"):
            m = re.match(rf"^{sec}\s*:\s*(.+)$", line, re.IGNORECASE)
            if m:
                val = m.group(1).strip()
                if sec == "skills":
                    buckets["skills"].extend([x.strip() for x in re.split(r"[,|;]+", val) if x.strip()])
                else:
                    buckets[sec].append(val)
                current_section = sec
                inline_handled = True
                break
        if inline_handled:
            continue

        if current_section == "skills":
            buckets["skills"].extend([x.strip() for x in re.split(r"[,|;]+", line) if x.strip()])
        elif current_section in buckets:
            buckets[current_section].append(line)

    return ExtractedResume(
        filename=filename,
        text=text,
        education="; ".join(buckets["education"][:2]),
        skills=buckets["skills"][:40],
        projects=buckets["projects"][:12],
        experience=buckets["experience"][:12],
        certifications=buckets["certifications"][:12],
    )
