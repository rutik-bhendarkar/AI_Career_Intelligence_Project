"""Resume parser extracted from the notebook with no Colab paths or display code."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from ai.common.data import CareerDataRepository
from ai.common.errors import DependencyUnavailableError, InvalidInputError
from ai.common.text import clean_text, clean_text_preserve_lines, extract_sections_from_text, normalize_skill


class ResumeParser:
    def __init__(self, repository: CareerDataRepository) -> None:
        self._repository = repository

    @staticmethod
    def _extract_pdf(path: Path) -> str:
        try:
            import pdfplumber
        except ImportError as exc:
            raise DependencyUnavailableError("pdfplumber is required for PDF resume parsing.") from exc
        text = ""
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return clean_text_preserve_lines(text)

    @staticmethod
    def _extract_docx(path: Path) -> str:
        try:
            from docx import Document
        except ImportError as exc:
            raise DependencyUnavailableError("python-docx is required for DOCX resume parsing.") from exc
        return clean_text_preserve_lines("\n".join(paragraph.text.strip() for paragraph in Document(path).paragraphs if paragraph.text.strip()))

    @staticmethod
    def _extract_txt(path: Path) -> str:
        return clean_text_preserve_lines(path.read_text(encoding="utf-8", errors="ignore"))

    @staticmethod
    def _ocr_pdf(path: Path) -> str:
        try:
            import pytesseract
            from pdf2image import convert_from_path
        except ImportError as exc:
            raise DependencyUnavailableError("pytesseract and pdf2image are required for OCR PDF fallback.") from exc
        return clean_text_preserve_lines("\n".join(filter(None, (pytesseract.image_to_string(page) for page in convert_from_path(path, dpi=250)))))

    def load_resume_text(self, file_path: str | Path) -> str:
        path = Path(file_path)
        if not path.is_file():
            raise InvalidInputError(f"Resume file does not exist: {path}")
        ext = path.suffix.lower()
        if ext == ".pdf":
            text = self._extract_pdf(path)
            return self._ocr_pdf(path) if len(text) < 50 else text
        if ext == ".docx":
            return self._extract_docx(path)
        if ext == ".txt":
            return self._extract_txt(path)
        raise InvalidInputError(f"Unsupported file type: {ext}")

    @staticmethod
    def extract_email(text: str) -> str:
        match = re.search(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", text)
        return match.group(0) if match else ""

    @staticmethod
    def extract_phone(text: str) -> str:
        for pattern in [r"(\+91[-\s]?\d{10})", r"(\d{10})", r"(\+\d{1,3}[-\s]?\d{6,14})"]:
            match = re.search(pattern, text)
            if match:
                return match.group(0)
        return ""

    @staticmethod
    def _extract_url(text: str, host: str) -> str:
        match = re.search(rf"(https?://(?:www\.)?{host}/[^\s]+|{host}/[^\s]+)", text, flags=re.IGNORECASE)
        return match.group(0) if match else ""

    @staticmethod
    def extract_name(text: str) -> str:
        ignored = {"resume", "cv", "curriculum vitae", "profile", "summary", "skills", "education", "experience", "projects", "contact", "objective"}
        for line in (line.strip() for line in text.split("\n") if line.strip()):
            if line.lower() in ignored or "@" in line or re.search(r"\d", line) or len(line.split()) > 4:
                continue
            return line
        return ""

    @staticmethod
    def extract_education(text: str) -> str:
        terms = ["b.tech", "btech", "b.e", "be", "m.tech", "mtech", "b.sc", "bsc", "m.sc", "msc", "phd", "diploma", "secondary", "higher secondary"]
        return " | ".join(line for line in (line.strip() for line in text.split("\n") if line.strip()) if any(term in line.lower() for term in terms))

    @staticmethod
    def extract_experience(text: str) -> str:
        matches: list[str] = []
        for pattern in [r"(\d+\+?\s+years?)", r"(\d+\+?\s+yrs?)", r"(internship)", r"(freelance)", r"(trainee)"]:
            matches.extend(re.findall(pattern, text.lower()))
        return " | ".join(sorted(set(matches)))

    def _skill_catalog(self) -> list[str]:
        frame = self._repository.frame("skills")
        skills: set[str] = set()
        for column in ["skill_name", "preferred_label", "alternative_labels"]:
            if column not in frame.columns:
                continue
            for value in frame[column].dropna().astype(str):
                parts = re.split(r"[|,;/]", value) if column == "alternative_labels" else [value]
                skills.update(filter(None, (clean_text(item).lower() for item in parts)))
        return sorted(skills)

    @staticmethod
    def extract_skills_from_text(text: str, skill_catalog: list[str]) -> list[str]:
        text_clean = normalize_skill(text)
        found: set[str] = set()
        for skill in sorted(skill_catalog, key=len, reverse=True):
            normalized = normalize_skill(skill)
            if normalized and re.search(r"\b" + re.escape(normalized) + r"\b", text_clean):
                found.add(skill)
        return sorted(found)

    def parse(self, file_path: str | Path) -> dict[str, Any]:
        text = self.load_resume_text(file_path)
        if not text or len(text.strip()) < 20:
            raise InvalidInputError("Could not extract text from resume.")
        path = Path(file_path)
        return {"file_name": path.name, "name": self.extract_name(text), "email": self.extract_email(text), "phone": self.extract_phone(text), "linkedin": self._extract_url(text, "linkedin\\.com"), "github": self._extract_url(text, "github\\.com"), "education": self.extract_education(text), "experience": self.extract_experience(text), "text_length": len(text), "sections": extract_sections_from_text(text), "skills": self.extract_skills_from_text(text, self._skill_catalog()), "raw_text": text}
