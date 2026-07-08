"""Generate reports, resumes, and notes as polished .docx files.

Claude drafts the content (as structured JSON), then python-docx renders it
into a real Word document saved under data/generated/.
"""
from __future__ import annotations

import json
import io
from pathlib import Path

from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from config import DATA_DIR
from modules.claude_client import get_client

OUTPUT_DIR = DATA_DIR / "generated"
OUTPUT_DIR.mkdir(exist_ok=True)

DOC_TYPES = ["report", "resume", "notes", "meeting minutes", "project proposal", "summary notes"]

SYSTEM_PROMPT = """\
You generate structured content for Word documents. Respond ONLY with JSON,
no other text, no markdown fences, in this exact shape:

{
  "title": "string",
  "sections": [
    {"heading": "string", "paragraphs": ["string", "string"]}
  ]
}

Keep paragraphs concise and professional. Produce 3-6 sections appropriate
to the requested document type.
"""


def _generate_structure(doc_type: str, prompt: str) -> dict:
    doc_type_lower = doc_type.lower()
    
    client = get_client()
    full_prompt = f"Document type: {doc_type_lower}\nRequest: {prompt}"
    raw = client.ask(full_prompt, system=SYSTEM_PROMPT, max_tokens=1800)
    cleaned = raw.strip().strip("`")
    if cleaned.startswith("json"):
        cleaned = cleaned[4:].strip()
    return json.loads(cleaned)


def _render_docx(structure: dict, filename: str = None) -> bytes | Path:
    """Render document structure to DOCX format.
    
    Returns bytes if filename is None (for streaming), 
    otherwise saves to file and returns path.
    """
    doc = Document()
    
    # Add title
    title = doc.add_heading(structure.get("title", "Untitled"), level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Add generated timestamp
    timestamp = doc.add_paragraph()
    timestamp.add_run("Generated on: ").bold = True
    from datetime import datetime
    timestamp.add_run(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    timestamp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    
    doc.add_paragraph()  # Spacing
    
    # Add sections
    for section in structure.get("sections", []):
        heading = doc.add_heading(section.get("heading", ""), level=1)
        heading.style.font.color.rgb = RGBColor(0, 51, 102)
        
        for para_text in section.get("paragraphs", []):
            p = doc.add_paragraph(para_text)
            p_format = p.paragraph_format
            p_format.line_spacing = 1.15
            p_format.space_after = Pt(6)
    
    if filename:
        out_path = OUTPUT_DIR / filename
        doc.save(out_path)
        return out_path
    else:
        # Return bytes for Streamlit download
        bytes_io = io.BytesIO()
        doc.save(bytes_io)
        bytes_io.seek(0)
        return bytes_io.getvalue()


def generate_document(
    title: str, 
    author: str,
    content: str, 
    doc_type: str = "report",
    return_bytes: bool = True
) -> bytes | Path:
    """Generate a document from user input.
    
    Args:
        title: Document title
        author: Author name
        content: Document content/prompt
        doc_type: Type of document
        return_bytes: If True, return bytes; if False, save to file and return path
    
    Returns:
        Bytes for download, or Path to saved file
    """
    doc_type_lower = doc_type.lower()
    
    # Create prompt for Claude
    full_prompt = f"""Create a professional {doc_type_lower} with the following details:

Title: {title}
Author: {author}

Content/Requirements: {content}

Generate structured sections with appropriate headings and paragraphs."""
    
    structure = _generate_structure(doc_type_lower, full_prompt)
    
    # Add author info to structure
    if "sections" in structure and len(structure["sections"]) > 0:
        structure["sections"][0]["paragraphs"].insert(0, f"Author: {author}")
    
    if return_bytes:
        return _render_docx(structure, filename=None)
    else:
        filename = f"{title.replace(' ', '_')}_{abs(hash(content)) % 10_000}.docx"
        return _render_docx(structure, filename=filename)


def generate_document_legacy(doc_type: str, prompt: str, filename: str | None = None) -> Path:
    """Legacy function for backward compatibility.
    
    Generate a .docx file for the given doc_type.
    Returns the saved file path.
    """
    structure = _generate_structure(doc_type, prompt)
    filename = filename or f"{doc_type}_{abs(hash(prompt)) % 10_000}.docx"
    if not filename.endswith(".docx"):
        filename += ".docx"
    return _render_docx(structure, filename)

