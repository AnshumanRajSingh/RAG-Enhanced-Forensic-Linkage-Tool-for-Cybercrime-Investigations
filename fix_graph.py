from pathlib import Path

p = Path("src/dashboard_app.py")
s = p.read_text(encoding="utf-8")

# Locate Tab 3 block
start_marker = "# TAB 3:"
end_marker = "# TAB 4:"
assert start_marker in s and end_marker in s, "Could not locate TAB 3 / TAB 4 markers"

start = s.index(start_marker)
end = s.index(end_marker)

new_tab3 = '''# TAB 3: Reliable Offline SVG Knowledge Graph (Works in All Streamlit Tabs)
with tab_graph:
    st.subheader("Entity Relationship Knowledge Graph")
    st.caption("Structured 4-lane forensic graph · Red = Suspect · Gold = Wallet · Blue = IP · Green = Evidence")

    import html as _html
    import streamlit.components.v1 as components

    lanes = {"EV": 120, "SUS": 380, "WAL": 640, "IP": 900}
    lane_counts = {"EV": 0, "SUS": 0, "WAL": 0, "IP": 0}
    nodes_map = {}
    edges_list = []

    def add_node(nid, label, lane, color, shape):
        if nid not in nodes_map:
            idx = lane_counts[lane]
            lane_counts[lane] += 1
            x = lanes[lane]
            y = 110 + idx * 140
            nodes_map[nid] = (x, y, label, color, shape)

    for r in st.session_state.records:
        ev_id = f"EV_{r['sha256'][:8]}"
        add_node(ev_id, r["filename"], "EV", "#2ea043", "rect")
        ents = r["entities"]

        for s_ent in ents["suspects"]:
            s_id = f"SUS_{s_ent}"
            add_node(s_id, s_ent, "SUS", "#f85149", "circle")
            edges_list.append((ev_id, s_id, "MENTIONS", "#8b949e"))

        for w in ents["wallets"]:
            w_id = f"WAL_{w}"
            add_node(w_id, f"{w[:6]}...{w[-4:]}", "WAL", "#d29922", "diamond")
            edges_list.append((ev_id, w_id, "MENTIONS", "#8b949e"))
            for s_ent in ents["suspects"]:
                edges_list.append((f"SUS_{s_ent}", w_id, "OWNS", "#d29922"))

        for ip in ents["ips"]:
            ip_id = f"IP_{ip}"
            add_node(ip_id, ip, "IP", "#58a6ff", "triangle")
            for s_ent in ents["suspects"]:
                edges_list.append((f"SUS_{s_ent}", ip_id, "CONNECTED_FROM", "#58a6ff"))

    max_rows = max(lane_counts.values()) if lane_counts.values() else 1
    svg_h = max(420, 140 + max_rows * 140)

    edge_svg = []
    for src, dst, lbl, col in edges_list:
        if src not in nodes_map or dst not in nodes_map:
            continue
        x1, y1 = nodes_map[src][0], nodes_map[src][1]
        x2, y2 = nodes_map[dst][0], nodes_map[dst][1]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 8
        edge_svg.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="2" marker-end="url(#arrow)" opacity="0.85" />'
            f'<text x="{mx}" y="{my}" fill="#c9d1d9" font-size="11" font-family="Segoe UI, sans-serif" text-anchor="middle">{_html.escape(lbl)}</text>'
        )

    node_svg = []
    for nid, (x, y, label, color, shape) in nodes_map.items():
        safe_lbl = _html.escape(label)
        if shape == "rect":
            geom = f'<rect x="{x-68}" y="{y-20}" width="136" height="40" rx="6" fill="#161b22" stroke="{color}" stroke-width="2.5"/>'
        elif shape == "diamond":
            geom = f'<polygon points="{x},{y-26} {x+30},{y} {x},{y+26} {x-30},{y}" fill="#161b22" stroke="{color}" stroke-width="2.5"/>'
        elif shape == "triangle":
            geom = f'<polygon points="{x},{y-26} {x+28},{y+22} {x-28},{y+22}" fill="#161b22" stroke="{color}" stroke-width="2.5"/>'
        else:
            geom = f'<circle cx="{x}" cy="{y}" r="24" fill="#161b22" stroke="{color}" stroke-width="2.5"/>'
        node_svg.append(
            f'<g>{geom}<text x="{x}" y="{y+44}" fill="#f0f6fc" font-size="13" font-weight="600" font-family="Segoe UI, sans-serif" text-anchor="middle">{safe_lbl}</text></g>'
        )

    lane_headers = (
        '<text x="120" y="34" fill="#2ea043" font-size="12" font-weight="700" font-family="Segoe UI, sans-serif" text-anchor="middle">EVIDENCE ARTIFACTS</text>'
        '<text x="380" y="34" fill="#f85149" font-size="12" font-weight="700" font-family="Segoe UI, sans-serif" text-anchor="middle">RESOLVED SUSPECTS</text>'
        '<text x="640" y="34" fill="#d29922" font-size="12" font-weight="700" font-family="Segoe UI, sans-serif" text-anchor="middle">CRYPTO WALLETS</text>'
        '<text x="900" y="34" fill="#58a6ff" font-size="12" font-weight="700" font-family="Segoe UI, sans-serif" text-anchor="middle">NETWORK RELAY IPs</text>'
    )

    svg_html = f"""
    <div style="background:#0e1117; border:1px solid #30363d; border-radius:8px; padding:12px; overflow-x:auto;">
      <svg viewBox="0 0 1040 {svg_h}" width="100%" height="{svg_h}" xmlns="http://www.w3.org/2000/svg">
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="26" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 0 L 10 5 L 0 10 z" fill="#8b949e"/>
          </marker>
        </defs>
        {lane_headers}
        {''.join(edge_svg)}
        {''.join(node_svg)}
      </svg>
    </div>
    """
    components.html(svg_html, height=svg_h + 40, scrolling=False)

'''

p.write_text(s[:start] + new_tab3 + s[end:], encoding="utf-8")
print("TAB3_SVG_PATCH_OK")