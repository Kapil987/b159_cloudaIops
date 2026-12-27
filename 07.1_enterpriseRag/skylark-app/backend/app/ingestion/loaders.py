"""
Document parsing via PyMuPDF (fitz) + lxml, replacing `unstructured`.
`unstructured[pdf,html]` pulls in `unstructured-inference` (torch-based
layout detection) purely for its "hi_res"/OCR strategies — dead weight
here since parse_pdf only ever used the plain-text "fast" strategy.
PyMuPDF is a compiled library with no ML dependency chain and gives
text-extraction quality close to `unstructured`'s fast path.
"""
from pathlib import Path

import pymupdf
from lxml import html as lxml_html


def parse_text(file_path: str) -> str:
    return Path(file_path).read_text(encoding="utf-8")


def parse_pdf(file_path: str) -> str:
    with pymupdf.open(file_path) as doc:
        pages = [page.get_text() for page in doc]
    return "\n\n".join(p.strip() for p in pages if p.strip())


def parse_html(file_path: str) -> str:
    tree = lxml_html.parse(file_path)
    text = tree.getroot().text_content()
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


def parse_file(file_path: str) -> str:
    ext = file_path.lower().rsplit(".", 1)[-1]
    if ext == "pdf":
        return parse_pdf(file_path)
    if ext in ("html", "htm"):
        return parse_html(file_path)
    if ext == "txt":
        return parse_text(file_path)
    raise ValueError(f"Unsupported file type: .{ext}")
