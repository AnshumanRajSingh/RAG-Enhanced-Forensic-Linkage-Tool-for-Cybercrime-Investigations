from pathlib import Path

p = Path("src/dashboard_app.py")
s = p.read_text(encoding="utf-8")

# 1. Patch Tab 3 edge rendering so cross-lane arrows curve cleanly around middle nodes
old_edge = """    edge_svg = []
    for src, dst, lbl, col in edges_list:
        if src not in nodes_map or dst not in nodes_map:
            continue
        x1, y1 = nodes_map[src][0], nodes_map[src][1]
        x2, y2 = nodes_map[dst][0], nodes_map[dst][1]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 8
        edge_svg.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="2" marker-end="url(#arrow)" opacity="0.85" />'
            f'<text x="{mx}" y="{my}" fill="#c9d1d9" font-size="11" font-family="Segoe UI, sans-serif" text-anchor="middle">{_html.escape(lbl)}</text>'
        )"""

new_edge = """    edge_svg = []
    for src, dst, lbl, col in edges_list:
        if src not in nodes_map or dst not in nodes_map:
            continue
        x1, y1 = nodes_map[src][0], nodes_map[src][1]
        x2, y2 = nodes_map[dst][0], nodes_map[dst][1]
        span = abs(x2 - x1)
        if span > 300 and y1 == y2:
            cy = y1 - 75 if lbl == "CONNECTED_FROM" else y1 + 85
            mx, my = (x1 + x2) / 2, (y1 + cy) / 2
            edge_svg.append(
                f'<path d="M {x1} {y1} Q {mx} {cy} {x2} {y2}" fill="none" stroke="{col}" stroke-width="2" marker-end="url(#arrow)" opacity="0.85" />'
                f'<text x="{mx}" y="{my}" fill="#c9d1d9" font-size="11" font-family="Segoe UI, sans-serif" text-anchor="middle" stroke="#0e1117" stroke-width="4" paint-order="stroke">{_html.escape(lbl)}</text>'
            )
        else:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 10
            edge_svg.append(
                f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="2" marker-end="url(#arrow)" opacity="0.85" />'
                f'<text x="{mx}" y="{my}" fill="#c9d1d9" font-size="11" font-family="Segoe UI, sans-serif" text-anchor="middle" stroke="#0e1117" stroke-width="4" paint-order="stroke">{_html.escape(lbl)}</text>'
            )"""

if old_edge in s:
    s = s.replace(old_edge, new_edge)

# 2. Replace Tab 4 with live loader from reports/week11_evaluation_metrics.json
start = s.index("# TAB 4:")
new_tab4 = '''# TAB 4: Live Metrics Loaded from Week 11 Evaluation JSON
with tab_eval:
    st.subheader("System Evaluation & Benchmark Summary")
    st.write("Quantitative evaluation loaded directly from `reports/week11_evaluation_metrics.json`.")

    import json
    metrics_path = _SRC_DIR.parent / "reports" / "week11_evaluation_metrics.json"
    if metrics_path.exists():
        m = json.loads(metrics_path.read_text(encoding="utf-8"))
        ner = m.get("ner_and_resolution", {})
        cyp = m.get("cypher_and_latency", {})
        fid = m.get("baseline_vs_hybrid_fidelity", {})
        bench_df = pd.DataFrame([
            {"Metric": "NER Precision", "Vector-Only Baseline": "N/A", "Hybrid Graph-RAG (Ours)": f"{ner.get('precision', 0)*100:.2f}%"},
            {"Metric": "NER Recall", "Vector-Only Baseline": "N/A", "Hybrid Graph-RAG (Ours)": f"{ner.get('recall', 0)*100:.2f}%"},
            {"Metric": "NER F1 Score", "Vector-Only Baseline": "N/A", "Hybrid Graph-RAG (Ours)": f"{ner.get('f1_score', 0)*100:.2f}%"},
            {"Metric": "Entity Resolution Accuracy", "Vector-Only Baseline": "N/A", "Hybrid Graph-RAG (Ours)": f"{ner.get('entity_resolution_accuracy', 0)*100:.2f}%"},
            {"Metric": "Cypher Syntax Accuracy", "Vector-Only Baseline": "N/A", "Hybrid Graph-RAG (Ours)": f"{cyp.get('cypher_syntax_accuracy', 0)*100:.2f}%"},
            {"Metric": "Guardrail Block Rate", "Vector-Only Baseline": "N/A", "Hybrid Graph-RAG (Ours)": f"{cyp.get('guardrail_block_rate', 0)*100:.2f}%"},
            {"Metric": "Factual Fidelity", "Vector-Only Baseline": f"{fid.get('vector_baseline_fidelity', 0)*100:.2f}%", "Hybrid Graph-RAG (Ours)": f"{fid.get('hybrid_graph_rag_fidelity', 0)*100:.2f}% (+{fid.get('fidelity_gain_pct', 0):.2f}%)"},
            {"Metric": "Citation Grounding Rate", "Vector-Only Baseline": f"{fid.get('vector_citation_grounding', 0)*100:.2f}%", "Hybrid Graph-RAG (Ours)": f"{fid.get('hybrid_citation_grounding', 0)*100:.2f}%"},
            {"Metric": "Mean Query Latency", "Vector-Only Baseline": "N/A", "Hybrid Graph-RAG (Ours)": f"{cyp.get('mean_latency_ms', 0):.2f} ms"},
            {"Metric": "P95 Query Latency", "Vector-Only Baseline": "N/A", "Hybrid Graph-RAG (Ours)": f"{cyp.get('p95_latency_ms', 0):.2f} ms"},
        ])
        st.table(bench_df)
        st.caption(f"Controlled validation set: {ner.get('total_gold_entities', 0)} gold entities -> {ner.get('total_resolved_clusters', 0)} resolved clusters; {cyp.get('queries_evaluated', 0)} evaluated queries.")
    else:
        st.warning("Metrics file `reports/week11_evaluation_metrics.json` not found.")
'''

s = s[:start] + new_tab4
p.write_text(s, encoding="utf-8")
print("FINAL_UI_PATCH_OK")