"""
Step 02 - Get plain text out of a PDF.

Maps to: 10_hr_agent_agentcore/agent/step1_read_pdf.py -> pdf_to_text()

Run:
    uv run python 02_pdf_to_text.py
"""
import sys
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.samples import JD_PDF, RESUME_PDFS


def extract_pdf_text(pdf_bytes: bytes) -> str:
    """Raw PDF bytes -> one string with the text of all pages."""
    # TODO 1: wrap the bytes in BytesIO, open with PdfReader, join page.extract_text() of every
    #         page with a newline (a page can return None, treat that as ""), strip the result.
    # >>> SOLUTION
    reader = PdfReader(BytesIO(pdf_bytes))
    return "\n".join((page.extract_text() or "") for page in reader.pages).strip()
    # <<< SOLUTION


def extract_pdf_file(path: Path) -> str:
    """Same as above but from a file on disk."""
    # TODO 2: read the file as bytes and reuse extract_pdf_text.
    # >>> SOLUTION
    return extract_pdf_text(Path(path).read_bytes())
    # <<< SOLUTION


def looks_scanned(text: str, min_chars: int = 50) -> bool:
    """True when a PDF has (almost) no text layer, e.g. a scanned image."""
    # TODO 3: return True when the text is shorter than min_chars. (Why does this matter? See questions.)
    # >>> SOLUTION
    return len(text.strip()) < min_chars
    # <<< SOLUTION


# ---- self-check (leave as is) ----
if __name__ == "__main__":
    jd = extract_pdf_file(JD_PDF)
    print("JD:", len(jd), "chars")
    print(jd[:300], "\n")
    assert not looks_scanned(jd)

    assert RESUME_PDFS, "no sample resumes found"
    for p in RESUME_PDFS:
        t = extract_pdf_file(p)
        print(f"{p.name}: {len(t)} chars")
        assert not looks_scanned(t)

    assert looks_scanned("")
    print("\nStep 02 OK")
