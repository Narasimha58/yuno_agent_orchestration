"""
File parser — extracts text content from uploaded attachments.
Supports: PDF, DOCX, XLSX, CSV, TXT, MD, JSON, PNG/JPG/JPEG/WEBP (as description).
"""
import io
import json
import csv
import base64
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


def parse_file(filename: str, content: bytes) -> dict:
    """
    Parse an uploaded file and return extracted text + metadata.
    Returns: { text, type, pages/rows, truncated, error }
    """
    ext = Path(filename).suffix.lower()
    MAX_CHARS = 12000  # limit injected into context

    try:
        # ── PDF ──────────────────────────────────────────────────────────
        if ext == ".pdf":
            import pdfplumber
            text_pages = []
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                for page in pdf.pages:
                    t = page.extract_text() or ""
                    text_pages.append(t)
            full_text = "\n\n--- Page Break ---\n\n".join(text_pages)
            truncated = len(full_text) > MAX_CHARS
            return {
                "text": full_text[:MAX_CHARS],
                "type": "PDF",
                "pages": len(text_pages),
                "truncated": truncated,
            }

        # ── DOCX ─────────────────────────────────────────────────────────
        elif ext == ".docx":
            from docx import Document
            doc = Document(io.BytesIO(content))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            full_text = "\n\n".join(paragraphs)
            truncated = len(full_text) > MAX_CHARS
            return {
                "text": full_text[:MAX_CHARS],
                "type": "Word Document",
                "paragraphs": len(paragraphs),
                "truncated": truncated,
            }

        # ── XLSX / XLS ────────────────────────────────────────────────────
        elif ext in (".xlsx", ".xls"):
            import openpyxl
            wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
            all_text = []
            total_rows = 0
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                all_text.append(f"=== Sheet: {sheet_name} ===")
                rows = list(ws.iter_rows(values_only=True))
                total_rows += len(rows)
                for row in rows[:200]:  # cap at 200 rows per sheet
                    cells = [str(c) if c is not None else "" for c in row]
                    all_text.append(" | ".join(cells))
            full_text = "\n".join(all_text)
            truncated = len(full_text) > MAX_CHARS
            return {
                "text": full_text[:MAX_CHARS],
                "type": "Excel Spreadsheet",
                "sheets": len(wb.sheetnames),
                "rows": total_rows,
                "truncated": truncated,
            }

        # ── CSV ───────────────────────────────────────────────────────────
        elif ext == ".csv":
            text = content.decode("utf-8", errors="replace")
            reader = csv.reader(io.StringIO(text))
            rows = list(reader)
            header = rows[0] if rows else []
            preview_rows = rows[:100]
            lines = [",".join(r) for r in preview_rows]
            full_text = "\n".join(lines)
            truncated = len(rows) > 100
            return {
                "text": full_text[:MAX_CHARS],
                "type": "CSV File",
                "columns": header,
                "total_rows": len(rows) - 1,
                "truncated": truncated,
            }

        # ── JSON ──────────────────────────────────────────────────────────
        elif ext == ".json":
            text = content.decode("utf-8", errors="replace")
            try:
                parsed = json.loads(text)
                pretty = json.dumps(parsed, indent=2, ensure_ascii=False)
            except Exception:
                pretty = text
            truncated = len(pretty) > MAX_CHARS
            return {
                "text": pretty[:MAX_CHARS],
                "type": "JSON File",
                "truncated": truncated,
            }

        # ── Plain text / Markdown / Code ──────────────────────────────────
        elif ext in (".txt", ".md", ".py", ".js", ".ts", ".html", ".css",
                     ".yaml", ".yml", ".toml", ".xml", ".sh", ".sql",
                     ".java", ".go", ".rs", ".cpp", ".c", ".h", ".r"):
            text = content.decode("utf-8", errors="replace")
            truncated = len(text) > MAX_CHARS
            return {
                "text": text[:MAX_CHARS],
                "type": f"Text File ({ext})",
                "lines": text.count("\n") + 1,
                "truncated": truncated,
            }

        # ── Images ────────────────────────────────────────────────────────
        elif ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"):
            from PIL import Image
            img = Image.open(io.BytesIO(content))
            width, height = img.size
            mode = img.mode
            size_kb = len(content) / 1024
            # Encode as base64 for vision-capable LLMs (future use)
            b64 = base64.b64encode(content).decode()
            return {
                "text": (
                    f"[Image file: {filename}]\n"
                    f"Dimensions: {width}x{height} pixels\n"
                    f"Mode: {mode} | Size: {size_kb:.1f} KB\n"
                    f"The image has been uploaded. Describe its contents based on the filename and any context provided."
                ),
                "type": f"Image ({ext.upper()})",
                "width": width,
                "height": height,
                "base64": b64[:500] + "...",  # truncated for logging
                "truncated": False,
            }

        else:
            # Try raw text decode
            try:
                text = content.decode("utf-8", errors="replace")
                return {
                    "text": text[:MAX_CHARS],
                    "type": f"File ({ext})",
                    "truncated": len(text) > MAX_CHARS,
                }
            except Exception:
                return {
                    "text": f"[Binary file: {filename} — {len(content)} bytes. Cannot extract text.]",
                    "type": "Binary File",
                    "truncated": False,
                }

    except Exception as e:
        logger.error(f"File parse error for {filename}: {e}")
        return {
            "text": f"[Error parsing {filename}: {e}]",
            "type": "Unknown",
            "error": str(e),
            "truncated": False,
        }


def build_file_context(parsed_files: list[dict]) -> str:
    """Build a context string to inject into agent system/user prompt."""
    if not parsed_files:
        return ""

    parts = ["\n\n--- ATTACHED FILES ---"]
    for f in parsed_files:
        parts.append(f"\n📎 File: {f['filename']} ({f['type']})")
        if f.get("pages"):
            parts.append(f"   Pages: {f['pages']}")
        if f.get("rows"):
            parts.append(f"   Rows: {f['rows']}")
        if f.get("columns"):
            parts.append(f"   Columns: {', '.join(str(c) for c in f['columns'][:10])}")
        if f.get("truncated"):
            parts.append("   ⚠ Content truncated to first 12,000 chars")
        parts.append("\nContent:")
        parts.append(f['text'])
        parts.append("\n--- END FILE ---")

    parts.append("\n--- END ATTACHED FILES ---\n")
    return "\n".join(parts)
