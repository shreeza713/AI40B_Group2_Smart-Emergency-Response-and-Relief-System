"""Zero-dependency PDF 1.4 generator for offline Preparedness Text Guides."""

import textwrap

_CHAR_REPLACEMENTS = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u2013": "-",
    "\u2014": "--",
    "\u2022": "*",
    "\u00a0": " ",
}


def _sanitize_pdf_text(text: str) -> str:
    cleaned = text or ""
    for src, dst in _CHAR_REPLACEMENTS.items():
        cleaned = cleaned.replace(src, dst)
    return cleaned.encode("latin-1", "replace").decode("latin-1")


def _escape_pdf_literal(text: str) -> str:
    return (
        _sanitize_pdf_text(text)
        .replace("\\", "\\\\")
        .replace("(", "\\(")
        .replace(")", "\\)")
    )


def build_guide_pdf(guide: dict) -> bytes:
    """Build a valid multi-page PDF document from a Text Preparedness Guide."""
    title = guide.get("title", "Preparedness Guide")
    category = guide.get("disaster_type", "General Emergency Preparedness")
    upload_date = str(guide.get("upload_date", ""))
    description = guide.get("description", "")
    content = guide.get("content", "")

    # Build styled lines: (font_key, font_size, text)
    lines = [
        ("F2", 16, f"RespONZa Preparedness Guide: {title}"),
        ("F1", 10, f"Category: {category}  |  Format: Text Guide  |  Date: {upload_date}"),
        ("F1", 10, "-" * 82),
    ]

    if description:
        lines.append(("F2", 12, "Overview"))
        for wrapped in textwrap.wrap(description, width=82):
            lines.append(("F1", 11, wrapped))
        lines.append(("F1", 10, ""))

    lines.append(("F2", 12, "Preparedness & Safety Instructions"))
    for raw_line in (content or "").splitlines():
        stripped = raw_line.strip()
        if not stripped:
            lines.append(("F1", 10, ""))
            continue
        is_heading = stripped.startswith("#") or (
            len(stripped) <= 65 and stripped.endswith(":")
        )
        display_line = stripped.lstrip("#").strip() if stripped.startswith("#") else stripped
        font = "F2" if is_heading else "F1"
        size = 11.5 if is_heading else 10.5
        for wrapped in textwrap.wrap(display_line, width=84):
            lines.append((font, size, wrapped))

    # Paginate into 612x792 (US Letter) pages
    pages_ops = []
    current_ops = ["BT"]
    y = 744.0

    for font, size, line_text in lines:
        line_step = size + 5.5
        if y < 56.0:
            current_ops.append("ET")
            pages_ops.append("\n".join(current_ops))
            current_ops = ["BT"]
            y = 744.0

        escaped = _escape_pdf_literal(line_text)
        current_ops.append(f"/{font} {size:.1f} Tf 50.0 {y:.1f} Td ({escaped}) Tj")
        # Reset text matrix per line for predictable absolute positioning
        current_ops[-1] = (
            f"1 0 0 1 50.0 {y:.1f} Tm /{font} {size:.1f} Tf ({escaped}) Tj"
        )
        y -= line_step

    current_ops.append("ET")
    pages_ops.append("\n".join(current_ops))

    # Assemble PDF objects
    objects = []

    # 1: Catalog, 2: Pages, 3: Helvetica, 4: Helvetica-Bold
    objects.append("<< /Type /Catalog /Pages 2 0 R >>")
    page_refs = []
    next_obj_id = 5
    page_entries = []

    for ops in pages_ops:
        content_id = next_obj_id
        page_id = next_obj_id + 1
        next_obj_id += 2
        page_refs.append(f"{page_id} 0 R")
        page_entries.append((content_id, page_id, ops))

    objects.append(f"<< /Type /Pages /Kids [{' '.join(page_refs)}] /Count {len(page_refs)} >>")
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    objects.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    for _content_id, page_id, ops in page_entries:
        ops_bytes = ops.encode("latin-1")
        objects.append(
            f"<< /Length {len(ops_bytes)} >>\nstream\n{ops}\nendstream"
        )
        objects.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> "
            f"/Contents {page_id - 1} 0 R >>"
        )

    chunks = [b"%PDF-1.4\n"]
    offsets = [0]
    for idx, body in enumerate(objects, start=1):
        offsets.append(sum(len(c) for c in chunks))
        obj_bytes = f"{idx} 0 obj\n{body}\nendobj\n".encode("latin-1")
        chunks.append(obj_bytes)

    xref_offset = sum(len(c) for c in chunks)
    xref_lines = [f"xref\n0 {len(objects) + 1}\n", "0000000000 65535 f \n"]
    for off in offsets[1:]:
        xref_lines.append(f"{off:010d} 00000 n \n")

    chunks.append("".join(xref_lines).encode("latin-1"))
    chunks.append(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref_offset}\n%%EOF\n".encode("latin-1")
    )
    return b"".join(chunks)
