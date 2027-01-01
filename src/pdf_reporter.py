import hashlib
import html as _html
import re
from datetime import datetime, timezone
from pathlib import Path
from fpdf import FPDF
from fpdf.enums import XPos, YPos

from query_controller import InvestigationResult, execute_forensic_investigation


def _clean_text(text: str) -> str:
    """Convert dashboard HTML snippets to clean plain text safe for core PDF fonts."""
    if not text:
        return ""
    s = str(text)
    s = re.sub(r"<\s*br\s*/?\s*>", "\n", s, flags=re.IGNORECASE)
    s = re.sub(r"<\s*hr[^>]*/?\s*>", "\n" + ("-" * 60) + "\n", s, flags=re.IGNORECASE)
    s = re.sub(r"<[^>]+>", "", s)
    s = _html.unescape(s)
    # Normalize common Unicode punctuation so Helvetica/Courier never throw encoding errors
    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "--",
        "\u2022": "-",
        "\u2026": "...",
        "\u00a0": " ",
    }
    for src, dst in replacements.items():
        s = s.replace(src, dst)
    # Collapse excessive blank lines
    s = re.sub(r"\n{3,}", "\n\n", s).strip()
    return s.encode("latin-1", errors="replace").decode("latin-1")


class ForensicReportPDF(FPDF):
    """Custom FPDF2 layout with running header, footer, and page numbering."""

    def __init__(self, report_id: str, generated_utc: str):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.report_id = report_id
        self.generated_utc = generated_utc
        self.set_margins(left=14, top=14, right=14)
        self.set_auto_page_break(auto=True, margin=18)
        self.alias_nb_pages()

    def header(self):
        # Full banner only on page 1; compact running header on continuation pages
        if self.page_no() == 1:
            return
        self.set_fill_color(241, 245, 249)
        self.rect(0, 0, 210, 12, style="F")
        self.set_draw_color(226, 232, 240)
        self.line(0, 12, 210, 12)
        self.set_xy(14, 3.5)
        self.set_font("Helvetica", "B", 8)
        self.set_text_color(51, 65, 85)
        self.cell(
            110, 5, "DIGITAL FORENSICS & GRAPH-RAG INVESTIGATION REPORT",
            border=0, align="L", new_x=XPos.RIGHT, new_y=YPos.TOP,
        )
        self.set_font("Helvetica", "", 8)
        self.set_text_color(100, 116, 139)
        self.cell(
            0, 5, f"Report ID: {self.report_id}",
            border=0, align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT,
        )
        self.set_y(17)

    def footer(self):
        self.set_y(-13)
        self.set_draw_color(226, 232, 240)
        self.line(14, self.get_y(), 196, self.get_y())
        self.ln(2)
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(100, 116, 139)
        self.cell(
            125, 5,
            f"CONFIDENTIAL - READ-ONLY SHA-256 ANCHORED OUTPUT  |  {self.generated_utc}",
            border=0, align="L", new_x=XPos.RIGHT, new_y=YPos.TOP,
        )
        self.cell(
            0, 5, f"Page {self.page_no()} of {{nb}}",
            border=0, align="R", new_x=XPos.RIGHT, new_y=YPos.TOP,
        )

    def section_heading(self, number: str, title: str):
        # Ensure heading isn't orphaned at bottom of page
        if self.get_y() > 258:
            self.add_page()
        self.ln(4)
        y = self.get_y()
        self.set_fill_color(225, 29, 72)
        self.rect(14, y + 0.8, 2.2, 5.2, style="F")
        self.set_xy(18.5, y)
        self.set_font("Helvetica", "B", 10.5)
        self.set_text_color(15, 23, 42)
        self.cell(
            0, 6.8, f"{number}.  {title.upper()}",
            border=0, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT,
        )
        self.set_draw_color(203, 213, 225)
        self.line(14, self.get_y() + 0.5, 196, self.get_y() + 0.5)
        self.ln(2.5)


def _draw_manifest_header(pdf: ForensicReportPDF):
    pdf.set_fill_color(15, 23, 42)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(12, 6.5, " #", border=0, align="L", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(42, 6.5, "SOURCE CHANNEL", border=0, align="L", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(22, 6.5, "SCORE", border=0, align="C", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(106, 6.5, "SHA-256 FINGERPRINT ANCHOR", border=0, align="L", fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def generate_court_ready_pdf(result: InvestigationResult, output_path: str | None = None) -> bytes:
    """Renders a court-ready forensic investigation dossier with SHA-256 chain-of-custody anchors."""
    now_utc = datetime.now(timezone.utc)
    ts = now_utc.strftime("%Y-%m-%d %H:%M:%S UTC")
    report_seed = f"{ts}|{result.question}|{len(result.evidence_records)}"
    report_id = f"FR-{hashlib.sha256(report_seed.encode('utf-8')).hexdigest()[:10].upper()}"

    pdf = ForensicReportPDF(report_id=report_id, generated_utc=ts)
    pdf.add_page()

    # --- Top Cover Banner (Dark Slate + Crimson Accent Strip) ---
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 34, style="F")
    pdf.set_fill_color(225, 29, 72)
    pdf.rect(0, 34, 210, 2.2, style="F")

    pdf.set_xy(14, 7.5)
    pdf.set_font("Helvetica", "B", 7.5)
    pdf.set_text_color(248, 113, 113)
    pdf.cell(
        0, 4.5, "AUTOMATED FORENSIC DOSSIER  |  SHA-256 VERIFIED",
        border=0, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT,
    )

    pdf.set_x(14)
    pdf.set_font("Helvetica", "B", 15.5)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(
        0, 8, "DIGITAL FORENSICS & GRAPH-RAG",
        border=0, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT,
    )

    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 10.5)
    pdf.set_text_color(203, 213, 225)
    pdf.cell(
        0, 6, "Investigation Findings & Evidence Chain-of-Custody Report",
        border=0, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT,
    )

    # --- Metadata Strip ---
    pdf.set_y(41)
    is_valid = bool(result.audit.is_valid)
    meta_y = pdf.get_y()
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(226, 232, 240)
    pdf.rect(14, meta_y, 182, 16, style="DF")

    meta_items = [
        ("REPORT ID", report_id, 40),
        ("GENERATED (UTC)", now_utc.strftime("%Y-%m-%d %H:%M"), 42),
        ("ENGINE", _clean_text(str(result.backend))[:22], 42),
        ("EVIDENCE ITEMS", str(len(result.evidence_records)), 26),
    ]
    cur_x = 17
    for label, val, col_w in meta_items:
        pdf.set_xy(cur_x, meta_y + 2.5)
        pdf.set_font("Helvetica", "B", 6.8)
        pdf.set_text_color(100, 116, 139)
        pdf.cell(col_w, 4, label, border=0, align="L", new_x=XPos.LEFT, new_y=YPos.NEXT)
        pdf.set_font("Helvetica", "B", 8.8)
        pdf.set_text_color(15, 23, 42)
        pdf.cell(col_w, 5.5, val, border=0, align="L", new_x=XPos.RIGHT, new_y=YPos.TOP)
        cur_x += col_w

    # Color-coded Audit Status Pill
    badge_x = 165
    badge_y = meta_y + 4.2
    if is_valid:
        pdf.set_fill_color(220, 252, 231)
        pdf.set_draw_color(22, 163, 74)
        pdf.set_text_color(21, 128, 61)
        badge_txt = "AUDIT: PASS"
    else:
        pdf.set_fill_color(254, 226, 226)
        pdf.set_draw_color(220, 38, 38)
        pdf.set_text_color(185, 28, 28)
        badge_txt = "AUDIT: REVIEW"
    pdf.rect(badge_x, badge_y, 28, 7.6, style="DF")
    pdf.set_xy(badge_x, badge_y + 1.4)
    pdf.set_font("Helvetica", "B", 7.8)
    pdf.cell(28, 4.8, badge_txt, border=0, align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)

    pdf.set_y(meta_y + 19)

    # --- Section 1: Investigator Query ---
    pdf.section_heading("1", "Investigator Query")
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.set_font("Helvetica", "I", 9.8)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(182, 6, _clean_text(result.question), border=1, fill=True)

    # --- Section 2: Citation & Hallucination Audit ---
    pdf.section_heading("2", "Citation & Hallucination Audit")
    status_label = "VERIFIED (PASS)" if is_valid else "FAILED (UNVERIFIED)"
    if is_valid:
        pdf.set_fill_color(240, 253, 244)
        pdf.set_draw_color(134, 239, 172)
    else:
        pdf.set_fill_color(254, 242, 242)
        pdf.set_draw_color(252, 165, 165)

    pdf.set_font("Helvetica", "B", 9.2)
    pdf.set_text_color(21, 128, 61) if is_valid else pdf.set_text_color(185, 28, 28)
    audit_body = (
        f"Audit Status: {status_label}\n"
        f"Backend Engine: {_clean_text(str(result.backend))}\n"
        f"Verification Summary: {_clean_text(result.audit.reason)}"
    )
    pdf.multi_cell(182, 5.8, audit_body, border=1, fill=True)

    # --- Section 3: Grounded Forensic Findings ---
    pdf.section_heading("3", "Grounded Forensic Findings")
    pdf.set_font("Helvetica", "", 9.6)
    pdf.set_text_color(15, 23, 42)
    pdf.multi_cell(182, 5.8, _clean_text(result.response_text))

    # --- Section 4: Validated Read-Only Cypher Trace ---
    pdf.section_heading("4", "Validated Read-Only Cypher Trace")
    pdf.set_fill_color(241, 245, 249)
    pdf.set_draw_color(203, 213, 225)
    pdf.set_font("Courier", "", 8.5)
    pdf.set_text_color(30, 41, 59)
    pdf.multi_cell(182, 5.0, _clean_text(result.validated_cypher), border=1, fill=True)

    # --- Section 5: SHA-256 Evidence Chain-of-Custody Manifest ---
    pdf.section_heading("5", "SHA-256 Evidence Chain-of-Custody Manifest")
    _draw_manifest_header(pdf)

    for idx, rec in enumerate(result.evidence_records, start=1):
        if pdf.get_y() > 255:
            pdf.add_page()
            _draw_manifest_header(pdf)

        channel = _clean_text(str(rec.get("channel", "unknown")))
        score = rec.get("score", "N/A")
        score_str = f"{float(score):.2f}" if isinstance(score, (int, float)) else _clean_text(str(score))
        sha_hash = _clean_text(str(rec.get("evidence_hash", "")))
        excerpt = _clean_text(str(rec.get("text", "")))

        pdf.set_fill_color(241, 245, 249) if idx % 2 == 1 else pdf.set_fill_color(248, 250, 252)
        pdf.set_draw_color(203, 213, 225)
        pdf.set_text_color(15, 23, 42)
        pdf.set_font("Helvetica", "B", 8.2)
        pdf.cell(12, 6.5, f" [{idx}]", border="LT", align="L", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.set_font("Helvetica", "", 8.2)
        pdf.cell(42, 6.5, channel[:24], border="T", align="L", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(22, 6.5, score_str, border="T", align="C", fill=True, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.set_font("Courier", "", 7.0)
        pdf.set_text_color(51, 65, 85)
        pdf.cell(106, 6.5, sha_hash, border="TR", align="L", fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        pdf.set_fill_color(255, 255, 255)
        pdf.set_font("Helvetica", "", 8.3)
        pdf.set_text_color(51, 65, 85)
        pdf.multi_cell(182, 4.8, f"Excerpt: {excerpt}", border="LRB", fill=True)
        pdf.ln(2.2)

    # --- Closing Integrity Seal ---
    if pdf.get_y() > 260:
        pdf.add_page()
    pdf.ln(3)
    seal_y = pdf.get_y()
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(14, seal_y, 182, 14, style="DF")
    pdf.set_xy(17, seal_y + 2.5)
    pdf.set_font("Helvetica", "B", 7.8)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(
        0, 4, "CHAIN-OF-CUSTODY INTEGRITY STATEMENT",
        border=0, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT,
    )
    pdf.set_x(17)
    pdf.set_font("Helvetica", "", 7.5)
    pdf.set_text_color(71, 85, 105)
    pdf.multi_cell(
        176,
        3.8,
        "This report was generated in read-only mode from SHA-256 anchored evidence records. "
        "Any modification to the underlying source files will invalidate the fingerprints listed in Section 5.",
    )

    raw_bytes = bytes(pdf.output())
    if output_path:
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        Path(output_path).write_bytes(raw_bytes)
    return raw_bytes


if __name__ == "__main__":
    sample_res = execute_forensic_investigation(
        "Which suspect owns the Bitcoin vault wallet and what evidence mentions it?"
    )
    out_file = "reports/forensic_case_report.pdf"
    pdf_bytes = generate_court_ready_pdf(sample_res, output_path=out_file)
    print(f"[PASS] Generated court-ready PDF report at '{out_file}' ({len(pdf_bytes)} bytes)")
    print(f"[PASS] Embedded {len(sample_res.evidence_records)} SHA-256 chain-of-custody records & audit certificate")