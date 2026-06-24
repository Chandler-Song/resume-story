"""Resume parsing module with data models and heuristic/LLM parsing."""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Optional

import yaml

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class Experience:
    """Work experience entry."""
    company: str = ""
    role: str = ""
    period: str = ""
    highlights: str = ""
    tech_stack: str = ""


@dataclass
class Education:
    """Education entry."""
    institution: str = ""
    degree: str = ""
    period: str = ""
    highlights: str = ""


@dataclass
class Project:
    """Project entry."""
    name: str = ""
    description: str = ""
    role: str = ""
    tech_stack: str = ""
    url: str = ""


@dataclass
class Resume:
    """Structured resume data."""
    name: str = ""
    title: str = ""
    summary: str = ""
    skills: list[str] = field(default_factory=list)
    experience: list[Experience] = field(default_factory=list)
    education: list[Education] = field(default_factory=list)
    projects: list[Project] = field(default_factory=list)
    languages: list[str] = field(default_factory=list)
    certifications: list[str] = field(default_factory=list)
    raw_text: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)


# ---------------------------------------------------------------------------
# Text Extraction
# ---------------------------------------------------------------------------

def _read_text_file(path: Path) -> str:
    """Read a plain text file."""
    return path.read_text(encoding="utf-8")


def _read_yaml_file(path: Path) -> str:
    """Read a YAML file and return raw text."""
    return path.read_text(encoding="utf-8")


def _read_json_file(path: Path) -> str:
    """Read a JSON file and return raw text."""
    return path.read_text(encoding="utf-8")


def _read_pdf_file(path: Path) -> str:
    """Extract text from a PDF file using pdfplumber."""
    try:
        import pdfplumber
    except ImportError:
        raise ImportError("pdfplumber is required for PDF parsing. Install it with: pip install pdfplumber")

    text_parts: list[str] = []
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n\n".join(text_parts)


def _read_markdown_file(path: Path) -> str:
    """Convert Markdown to plain text."""
    raw = path.read_text(encoding="utf-8")
    try:
        import markdown
        html = markdown.markdown(raw)
        # Strip HTML tags
        text = re.sub(r"<[^>]+>", "", html)
        return text.strip()
    except ImportError:
        # Fallback: strip common markdown syntax manually
        text = raw
        text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)  # headers
        text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)  # bold
        text = re.sub(r"\*(.+?)\*", r"\1", text)  # italic
        text = re.sub(r"\[(.+?)\]\(.+?\)", r"\1", text)  # links
        text = re.sub(r"^[-*+]\s+", "", text, flags=re.MULTILINE)  # list items
        return text.strip()


def extract_text(path: Path) -> str:
    """Extract text from a file based on its extension."""
    ext = path.suffix.lower()
    readers = {
        ".txt": _read_text_file,
        ".yaml": _read_yaml_file,
        ".yml": _read_yaml_file,
        ".json": _read_json_file,
        ".pdf": _read_pdf_file,
        ".md": _read_markdown_file,
    }
    reader = readers.get(ext)
    if reader is None:
        raise ValueError(f"Unsupported file format: {ext}. Supported: {', '.join(readers.keys())}")
    return reader(path)


# ---------------------------------------------------------------------------
# Structured Format Parsing (YAML / JSON)
# ---------------------------------------------------------------------------

def _parse_experience_list(items: list[dict]) -> list[Experience]:
    result = []
    for item in items:
        result.append(Experience(
            company=str(item.get("company", "")),
            role=str(item.get("role", "")),
            period=str(item.get("period", "")),
            highlights=str(item.get("highlights", "")),
            tech_stack=str(item.get("tech_stack", "")),
        ))
    return result


def _parse_education_list(items: list[dict]) -> list[Education]:
    result = []
    for item in items:
        result.append(Education(
            institution=str(item.get("institution", "")),
            degree=str(item.get("degree", "")),
            period=str(item.get("period", "")),
            highlights=str(item.get("highlights", "")),
        ))
    return result


def _parse_project_list(items: list[dict]) -> list[Project]:
    result = []
    for item in items:
        result.append(Project(
            name=str(item.get("name", "")),
            description=str(item.get("description", "")),
            role=str(item.get("role", "")),
            tech_stack=str(item.get("tech_stack", "")),
            url=str(item.get("url", "")),
        ))
    return result


def _parse_structured(data: dict) -> Resume:
    """Parse a dict (from YAML or JSON) into a Resume object."""
    return Resume(
        name=str(data.get("name", "")),
        title=str(data.get("title", "")),
        summary=str(data.get("summary", "")),
        skills=data.get("skills", []),
        experience=_parse_experience_list(data.get("experience", [])),
        education=_parse_education_list(data.get("education", [])),
        projects=_parse_project_list(data.get("projects", [])),
        languages=data.get("languages", []),
        certifications=data.get("certifications", []),
    )


def parse_yaml(text: str) -> Resume:
    """Parse YAML text into a Resume object."""
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError("YAML content is not a mapping at the top level.")
    return _parse_structured(data)


def parse_json(text: str) -> Resume:
    """Parse JSON text into a Resume object."""
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("JSON content is not an object at the top level.")
    return _parse_structured(data)


# ---------------------------------------------------------------------------
# Heuristic Parsing (Unstructured Text)
# ---------------------------------------------------------------------------

# Section title patterns (Chinese + English)
_SECTION_PATTERNS: dict[str, re.Pattern] = {
    "summary": re.compile(
        r"^(?:个人(?:简介|概述|总结)|自我评价|self[_\s-]?summary|about\s*me|profile|objective)$",
        re.IGNORECASE,
    ),
    "experience": re.compile(
        r"^(?:工作(?:经历|经验)|职业经历|work\s*experience|employment|career)$",
        re.IGNORECASE,
    ),
    "education": re.compile(
        r"^(?:教育(?:经历|背景)|education(?:al)?(?:\s*background)?)$",
        re.IGNORECASE,
    ),
    "skills": re.compile(
        r"^(?:(?:专业)?技能|技术栈|skills?|tech(?:nical)?\s*skills?)$",
        re.IGNORECASE,
    ),
    "projects": re.compile(
        r"^(?:项目(?:经历|经验)|projects?)$",
        re.IGNORECASE,
    ),
    "certifications": re.compile(
        r"^(?:证书|认证|certifications?|licenses?)$",
        re.IGNORECASE,
    ),
}

# Time period pattern: e.g. 2020.06 - 2023.12, 2020/01 – Present, etc.
_PERIOD_RE = re.compile(
    r"(\d{4}[./]\d{1,2})\s*[-–—~至到]\s*(?:(\d{4}[./]\d{1,2})|([Pp]resent|[Nn]ow|至今|现在))"
)


def _classify_line(line: str) -> Optional[str]:
    """Return section type if the line is a section title, else None."""
    stripped = line.strip()
    for section_type, pattern in _SECTION_PATTERNS.items():
        if pattern.match(stripped):
            return section_type
    return None


def _split_sections(lines: list[str]) -> dict[str, list[str]]:
    """Split text lines into sections based on title detection."""
    sections: dict[str, list[str]] = {"_header": []}
    current_section = "_header"

    for line in lines:
        section_type = _classify_line(line)
        if section_type:
            current_section = section_type
            sections.setdefault(current_section, [])
        else:
            sections.setdefault(current_section, []).append(line)

    return sections


def _extract_name(lines: list[str]) -> str:
    """Extract name from the first non-empty line."""
    for line in lines:
        stripped = line.strip()
        if stripped and not _classify_line(stripped):
            return stripped
    return ""


def _extract_period(text: str) -> str:
    """Extract a time period string from text."""
    m = _PERIOD_RE.search(text)
    if m:
        end = m.group(2) or m.group(3) or "Present"
        return f"{m.group(1)} - {end}"
    return ""


def _parse_experience_heuristic(lines: list[str]) -> list[Experience]:
    """Heuristically parse experience entries from lines."""
    experiences: list[Experience] = []
    current_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_lines:
                experiences.append(_build_experience(current_lines))
                current_lines = []
            continue
        # Detect new entry by presence of a time period and no indentation
        if _PERIOD_RE.search(stripped) and not line.startswith((" ", "\t")):
            if current_lines:
                experiences.append(_build_experience(current_lines))
            current_lines = [stripped]
        else:
            current_lines.append(stripped)

    if current_lines:
        experiences.append(_build_experience(current_lines))

    return experiences


def _build_experience(lines: list[str]) -> Experience:
    """Build an Experience from a group of lines."""
    period = ""
    company = ""
    role = ""
    highlights_parts: list[str] = []
    tech = ""

    for line in lines:
        p = _extract_period(line)
        if p and not period:
            period = p

        # Try to detect company/role from first line patterns
        if not company and not role:
            # Common patterns: "Company - Role" or "Role @ Company"
            m = re.match(r"^(.+?)\s*[-|–—]\s*(.+)$", line)
            if m:
                company = m.group(1).strip()
                role = m.group(2).strip()
                continue
            m = re.match(r"^(.+?)\s*[@]\s*(.+)$", line)
            if m:
                role = m.group(1).strip()
                company = m.group(2).strip()
                continue
            # If neither pattern matched, use first line as company
            company = line
            continue

        # Check for tech stack indicators
        if re.match(r"^(?:技术栈|tech\s*stack|技术)[:：]\s*", line, re.IGNORECASE):
            tech = re.sub(r"^(?:技术栈|tech\s*stack|技术)[:：]\s*", "", line, flags=re.IGNORECASE).strip()
            continue

        highlights_parts.append(line)

    return Experience(
        company=company,
        role=role,
        period=period,
        highlights="\n".join(highlights_parts).strip(),
        tech_stack=tech,
    )


def _parse_education_heuristic(lines: list[str]) -> list[Education]:
    """Heuristically parse education entries from lines."""
    educations: list[Education] = []
    current_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_lines:
                educations.append(_build_education(current_lines))
                current_lines = []
            continue
        if _PERIOD_RE.search(stripped) and not line.startswith((" ", "\t")):
            if current_lines:
                educations.append(_build_education(current_lines))
            current_lines = [stripped]
        else:
            current_lines.append(stripped)

    if current_lines:
        educations.append(_build_education(current_lines))

    return educations


def _build_education(lines: list[str]) -> Education:
    """Build an Education from a group of lines."""
    period = ""
    institution = ""
    degree = ""
    highlights_parts: list[str] = []

    for i, line in enumerate(lines):
        p = _extract_period(line)
        if p and not period:
            period = p

        if i == 0:
            # First line: try "Institution - Degree" or just Institution
            m = re.match(r"^(.+?)\s*[-|–—]\s*(.+)$", line)
            if m:
                institution = m.group(1).strip()
                degree = m.group(2).strip()
            else:
                institution = line
        else:
            highlights_parts.append(line)

    return Education(
        institution=institution,
        degree=degree,
        period=period,
        highlights="\n".join(highlights_parts).strip(),
    )


def _parse_projects_heuristic(lines: list[str]) -> list[Project]:
    """Heuristically parse project entries from lines."""
    projects: list[Project] = []
    current_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            if current_lines:
                projects.append(_build_project(current_lines))
                current_lines = []
            continue
        # New project detection: line without indent and has length > 2
        if not line.startswith((" ", "\t")) and len(stripped) > 2:
            if current_lines:
                projects.append(_build_project(current_lines))
            current_lines = [stripped]
        else:
            current_lines.append(stripped)

    if current_lines:
        projects.append(_build_project(current_lines))

    return projects


def _build_project(lines: list[str]) -> Project:
    """Build a Project from a group of lines."""
    name = lines[0] if lines else ""
    desc_parts: list[str] = []
    tech = ""
    role = ""
    url = ""

    for line in lines[1:]:
        if re.match(r"^(?:技术栈|tech\s*stack)[:：]\s*", line, re.IGNORECASE):
            tech = re.sub(r"^(?:技术栈|tech\s*stack)[:：]\s*", "", line, flags=re.IGNORECASE).strip()
        elif re.match(r"^(?:角色|role)[:：]\s*", line, re.IGNORECASE):
            role = re.sub(r"^(?:角色|role)[:：]\s*", "", line, flags=re.IGNORECASE).strip()
        else:
            # Check for URL
            url_match = re.search(r"(https?://\S+)", line)
            if url_match and not url:
                url = url_match.group(1)
            desc_parts.append(line)

    return Project(
        name=name,
        description="\n".join(desc_parts).strip(),
        role=role,
        tech_stack=tech,
        url=url,
    )


def _parse_skills_heuristic(lines: list[str]) -> list[str]:
    """Extract skills from lines."""
    skills: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        # Try splitting by common delimiters
        parts = re.split(r"[/,，、;；|]", stripped)
        for part in parts:
            part = part.strip().lstrip("-•*· ")
            if part:
                skills.append(part)
    return skills


def _parse_certifications_heuristic(lines: list[str]) -> list[str]:
    """Extract certifications from lines."""
    certs: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped:
            certs.append(stripped.lstrip("-•*· "))
    return certs


def _parse_languages_heuristic(lines: list[str]) -> list[str]:
    """Extract languages from lines."""
    langs: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped:
            langs.append(stripped.lstrip("-•*· "))
    return langs


def parse_heuristic(text: str) -> Resume:
    """Parse unstructured text into a Resume using heuristic rules."""
    lines = text.splitlines()
    sections = _split_sections(lines)

    name = _extract_name(lines)

    # Title: second non-empty line if first is name
    title = ""
    header_lines = [l.strip() for l in sections.get("_header", []) if l.strip()]
    if len(header_lines) >= 2:
        title = header_lines[1]

    summary = "\n".join(l.strip() for l in sections.get("summary", []) if l.strip()).strip()
    skills = _parse_skills_heuristic(sections.get("skills", []))
    experience = _parse_experience_heuristic(sections.get("experience", []))
    education = _parse_education_heuristic(sections.get("education", []))
    projects = _parse_projects_heuristic(sections.get("projects", []))
    languages = _parse_languages_heuristic(sections.get("languages", []))
    certifications = _parse_certifications_heuristic(sections.get("certifications", []))

    return Resume(
        name=name,
        title=title,
        summary=summary,
        skills=skills,
        experience=experience,
        education=education,
        projects=projects,
        languages=languages,
        certifications=certifications,
        raw_text=text,
    )


# ---------------------------------------------------------------------------
# LLM Normalization
# ---------------------------------------------------------------------------

_LLM_NORMALIZE_PROMPT = """You are a resume parsing assistant. Convert the following unstructured resume text into a structured JSON object.

The JSON must have this exact schema:
{
  "name": "full name",
  "title": "job title or position",
  "summary": "personal summary or objective",
  "skills": ["skill1", "skill2", ...],
  "experience": [
    {
      "company": "company name",
      "role": "job role",
      "period": "start - end",
      "highlights": "key achievements",
      "tech_stack": "technologies used"
    }
  ],
  "education": [
    {
      "institution": "school name",
      "degree": "degree and major",
      "period": "start - end",
      "highlights": "achievements"
    }
  ],
  "projects": [
    {
      "name": "project name",
      "description": "project description",
      "role": "your role",
      "tech_stack": "technologies",
      "url": ""
    }
  ],
  "languages": ["language1", "language2"],
  "certifications": ["cert1", "cert2"]
}

Return ONLY valid JSON, no extra text.

Resume text:
---
{text}
---
"""


def parse_with_llm(
    text: str,
    *,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    api_url: Optional[str] = None,
) -> Resume:
    """Parse unstructured text into a Resume using LLM normalization.

    Falls back to heuristic parsing if LLM fails.
    """
    # Resolve credentials from arguments or environment
    resolved_key = api_key or os.environ.get("LLM_API_KEY", "")
    resolved_url = api_url or os.environ.get("LLM_API_URL", "")
    resolved_model = model or "gpt-4o-mini"

    try:
        from llmdog import call_llm  # type: ignore[import-untyped]

        prompt = _LLM_NORMALIZE_PROMPT.format(text=text)
        response = call_llm(
            prompt,
            model=resolved_model,
            api_key=resolved_key,
            api_url=resolved_url,
        )

        # Extract JSON from response (handle markdown code blocks)
        json_str = response.strip()
        if json_str.startswith("```"):
            json_str = re.sub(r"^```(?:json)?\s*", "", json_str)
            json_str = re.sub(r"\s*```$", "", json_str)

        data = json.loads(json_str)
        resume = _parse_structured(data)
        resume.raw_text = text
        logger.info("LLM normalization succeeded.")
        return resume

    except Exception as e:
        logger.warning(f"LLM normalization failed: {e}. Falling back to heuristic parsing.")
        return parse_heuristic(text)


# ---------------------------------------------------------------------------
# Main Entry Point
# ---------------------------------------------------------------------------

def parse_resume(
    path: Path,
    *,
    use_llm: bool = False,
    model: Optional[str] = None,
    api_key: Optional[str] = None,
    api_url: Optional[str] = None,
) -> Resume:
    """Parse a resume file into a structured Resume object.

    Args:
        path: Path to the resume file.
        use_llm: Whether to use LLM normalization for unstructured formats.
        model: LLM model name.
        api_key: LLM API key (or set LLM_API_KEY env var).
        api_url: LLM API URL (or set LLM_API_URL env var).

    Returns:
        A Resume object with parsed data.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Resume file not found: {path}")

    text = extract_text(path)
    ext = path.suffix.lower()

    # Structured formats: parse directly
    if ext in (".yaml", ".yml"):
        logger.info("Parsing YAML file directly.")
        resume = parse_yaml(text)
        resume.raw_text = text
        return resume

    if ext == ".json":
        logger.info("Parsing JSON file directly.")
        resume = parse_json(text)
        resume.raw_text = text
        return resume

    # Unstructured formats: use LLM or heuristic
    if use_llm:
        logger.info("Using LLM normalization for unstructured format.")
        return parse_with_llm(text, model=model, api_key=api_key, api_url=api_url)

    logger.info("Using heuristic parsing for unstructured format.")
    return parse_heuristic(text)
