from streamlit_agraph import Config, Edge, Node


def build_forensic_graph_elements() -> tuple[list[Node], list[Edge], Config]:
    """Constructs interactive graph nodes, edges, and physics config for the forensic case graph."""
    nodes = [
        Node(
            id="suspect_darkkni9ht",
            label="Suspect: DarkKni9ht\n(Risk: 0.94)",
            size=28,
            color="#EF4444",
            shape="dot",
        ),
        Node(
            id="wallet_vault",
            label="Wallet: 1A1zP1eP...DivfNa\n(Vault | 4.25 BTC)",
            size=24,
            color="#F59E0B",
            shape="diamond",
        ),
        Node(
            id="wallet_escrow",
            label="Darknet Escrow Cluster\n(11.80 BTC Total)",
            size=22,
            color="#F97316",
            shape="diamond",
        ),
        Node(
            id="ip_relay",
            label="Relay IP: 203.0.113.88\n(Port 443 SSH)",
            size=20,
            color="#3B82F6",
            shape="triangle",
        ),
        Node(
            id="ev_chat",
            label="Evidence [SHA256:667fd2f7]\n(chat_log)",
            size=18,
            color="#10B981",
            shape="square",
        ),
        Node(
            id="ev_ledger",
            label="Evidence [SHA256:fd0a46aa]\n(blockchain_report)",
            size=18,
            color="#10B981",
            shape="square",
        ),
    ]

    edges = [
        Edge(source="suspect_darkkni9ht", target="wallet_vault", label="OWNS"),
        Edge(source="suspect_darkkni9ht", target="ip_relay", label="CONNECTED_FROM"),
        Edge(source="wallet_vault", target="wallet_escrow", label="TRANSFERRED_TO (11.80 BTC)"),
        Edge(source="ev_chat", target="suspect_darkkni9ht", label="MENTIONS"),
        Edge(source="ev_chat", target="wallet_vault", label="MENTIONS"),
        Edge(source="ev_ledger", target="wallet_escrow", label="MENTIONS"),
    ]

    config = Config(
        width="100%",
        height=420,
        directed=True,
        physics=True,
        hierarchical=False,
        nodeHighlightBehavior=True,
        highlightColor="#FBBF24",
    )
    return nodes, edges, config


if __name__ == "__main__":
    nodes, edges, config = build_forensic_graph_elements()
    print(f"[PASS] Built Streamlit-Agraph forensic topology ({len(nodes)} nodes, {len(edges)} edges)")
    for edge in edges:
        print(f"[PASS] Edge: ({edge.source}) -[:{edge.label}]-> ({edge.to})")
