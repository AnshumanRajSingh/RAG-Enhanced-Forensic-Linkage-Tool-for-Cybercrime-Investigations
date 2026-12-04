import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from graph_visualizer import build_forensic_graph_elements
from pdf_reporter import generate_court_ready_pdf
from query_controller import execute_forensic_investigation


def render_dashboard() -> None:
    import streamlit as st
    from streamlit_agraph import agraph

    st.set_page_config(page_title="Forensic Graph-RAG Workbench", page_icon="🔍", layout="wide")
    st.title("🔍 Forensic Graph-RAG Investigation Workbench")
    st.caption("Hybrid Qdrant + Read-Only Neo4j Cypher | SHA-256 Hallucination Guard | Court-Ready PDF Export")

    with st.sidebar:
        st.header("Investigation Controls")
        preset = st.selectbox(
            "Sample Forensic Prompts",
            [
                "Which suspect owns the Bitcoin vault wallet and what evidence mentions it?",
                "Trace outbound SSH relay network activity linked to the suspect.",
                "List all verified forensic evidence records with SHA-256 anchors.",
            ],
        )
        top_k = st.slider("Vector Top-K Chunks", min_value=1, max_value=5, value=2)
        st.divider()
        st.markdown("**Security Guardrails Active:**")
        st.success("Read-Only Cypher Validator: ON")
        st.success("SHA-256 Citation Verifier: ON")

    col_left, col_right = st.columns([1.15, 1])

    with col_left:
        st.subheader("1. Natural Language Forensic Query")
        question = st.text_area("Enter investigation question:", value=preset, height=90)
        run_clicked = st.button("Run Grounded Investigation", type="primary", use_container_width=True)

        if run_clicked or "last_result" not in st.session_state:
            st.session_state["last_result"] = execute_forensic_investigation(question, top_k=top_k)

        result = st.session_state["last_result"]

        st.subheader("2. Citation-Verified Response")
        if result.audit.is_valid:
            st.success(f"AUDIT PASSED — {result.audit.reason} ({result.backend})")
        else:
            st.error(f"AUDIT BLOCKED — {result.audit.reason}")

        st.markdown(result.response_text)

        with st.expander("View Validated Read-Only Cypher Query"):
            st.code(result.validated_cypher, language="cypher")

        with st.expander("View Retrieved SHA-256 Evidence Records"):
            for rec in result.evidence_records:
                st.markdown(f"**`[SHA256:{rec['evidence_hash'][:16]}]`** (`{rec['channel']}`, score=`{rec['score']}`)")
                st.write(rec["text"])

        pdf_bytes = generate_court_ready_pdf(result)
        st.download_button(
            label="📄 Export Court-Ready PDF Report",
            data=pdf_bytes,
            file_name="forensic_investigation_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

    with col_right:
        st.subheader("3. Interactive Suspect-Wallet-Evidence Graph")
        nodes, edges, config = build_forensic_graph_elements()
        agraph(nodes=nodes, edges=edges, config=config)


def _is_streamlit_runtime() -> bool:
    try:
        from streamlit.runtime import exists
        return bool(exists())
    except Exception:
        return False


if __name__ == "__main__":
    if _is_streamlit_runtime():
        render_dashboard()
    else:
        nodes, edges, _ = build_forensic_graph_elements()
        res = execute_forensic_investigation("Which suspect owns the Bitcoin vault wallet and what evidence mentions it?")
        pdf_bytes = generate_court_ready_pdf(res)
        print(f"[PASS] Dashboard module verified (graph={len(nodes)} nodes/{len(edges)} edges, audit={res.audit.is_valid})")
        print(f"[PASS] Live PDF export pipeline ready ({len(pdf_bytes)} bytes) -> launch UI with: streamlit run src/dashboard_app.py")
