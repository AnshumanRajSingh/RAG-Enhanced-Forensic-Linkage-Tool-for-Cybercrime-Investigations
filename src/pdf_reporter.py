from datetime import datetime, timezone
from pathlib import Path
from fpdf import FPDF

from query_controller import InvestigationResult, execute_forensic_investigation


def generate_court_ready_pdf(result: InvestigationResult, output_path: str | None = None) -> bytes:
    """Renders a court-ready forensic investigation dossier with SHA-256 chain-of-custody anchors."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_fill_color(15, 23, 42)
    pdf.rect(0, 0, 210, 28, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 15)
    pdf.set_xy(12, 8)
    pdf.cell(0, 7, "DIGITAL FORENSICS & GRAPH-RAG INVESTIGATION REPORT", ln=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_x(12)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    pdf.cell(0, 5, f"Generated: {ts} | Chain-of-Custody Mode: SHA-256 Anchored Read-Only", ln=True)

    pdf.ln(10)
    pdf.set_text_color(15, 23, 42)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "1. INVESTIGATOR QUERY", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, result.question)
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "2. CITATION & HALLUCINATION AUDIT", ln=True)
    pdf.set_font("Helvetica", "", 10)
    status_label = "VERIFIED (PASS)" if result.audit.is_valid else "FAILED (UNVERIFIED)"
    pdf.multi_cell(0, 6, f"Audit Status: {status_label}\nBackend Engine: {result.backend}\nSummary: {result.audit.reason}")
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "3. GROUNDED FORENSIC FINDINGS", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, result.response_text)
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "4. VALIDATED READ-ONLY CYPHER TRACE", ln=True)
    pdf.set_font("Courier", "", 9)
    pdf.multi_cell(0, 5, result.validated_cypher)
    pdf.ln(3)

    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 7, "5. SHA-256 EVIDENCE CHAIN-OF-CUSTODY MANIFEST", ln=True)
    pdf.set_font("Helvetica", "", 9)
    for idx, rec in enumerate(result.evidence_records, start=1):
        pdf.multi_cell(
            0,
            5,
            f"[{idx}] SHA-256: {rec['evidence_hash']}\n"
            f"    Channel: {rec['channel']} | Score: {rec['score']}\n"
            f"    Excerpt: {rec['text']}",
        )
        pdf.ln(2)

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
