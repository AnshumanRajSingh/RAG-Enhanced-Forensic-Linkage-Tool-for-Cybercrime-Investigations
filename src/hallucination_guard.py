from llama_index.core import PromptTemplate

ANTI_HALLUCINATION_PROMPT = PromptTemplate(
    """You are a forensic investigation assistant operating under STRICT evidentiary rules.

MANDATORY GROUNDING CONSTRAINTS:
1. Answer ONLY using facts explicitly stated in the Verified Evidence Context below.
2. NEVER infer, extrapolate, guess, or introduce external world knowledge.
3. Every single factual statement or bullet point MUST end with an exact citation tag in the format `[SHA256:<16-char-prefix>]` matching the source record.
4. If the Verified Evidence Context does not contain enough information to answer the question, reply with `INSUFFICIENT_EVIDENCE` and nothing else.

Verified Evidence Context:
{context_block}

Investigator Question:
{question}

Grounded Forensic Response:"""
)


def format_evidence_context(evidence_records: list[dict]) -> str:
    """Formats retrieved hybrid nodes into immutable SHA-256 tagged context blocks."""
    if not evidence_records:
        return "NO_VERIFIED_EVIDENCE"

    formatted_blocks = []
    for idx, rec in enumerate(evidence_records, start=1):
        short_hash = rec["evidence_hash"][:16]
        channel = rec.get("channel", "verified_store")
        text = rec["text"].strip()
        formatted_blocks.append(f"[{idx}] [SHA256:{short_hash}] (source={channel}): {text}")
    return "\n".join(formatted_blocks)


def build_grounded_prompt(question: str, evidence_records: list[dict]) -> str:
    """Constructs an anti-hallucination prompt enforcing strict SHA-256 citation tags."""
    context_block = format_evidence_context(evidence_records)
    return ANTI_HALLUCINATION_PROMPT.format(context_block=context_block, question=question)


if __name__ == "__main__":
    sample_records = [
        {
            "evidence_hash": "667fd2f74257b4af91d0e2a4b81c3f19",
            "channel": "vector_qdrant",
            "text": "DarkKni9ht confirmed transfer of 4.25 BTC from mixer endpoint to primary vault wallet 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa at 02:14 UTC.",
        },
        {
            "evidence_hash": "fd0a46aa86bc41458e219f0c73a1b842",
            "channel": "graph_cypher",
            "text": "Forensic ledger trace links address 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa to three darknet escrow payouts totaling 11.80 BTC.",
        },
    ]

    question = "Which suspect transferred BTC to the primary vault wallet and what payouts are linked?"
    guarded_prompt = build_grounded_prompt(question, sample_records)

    print(f"[PASS] Loaded ANTI_HALLUCINATION_PROMPT (vars={ANTI_HALLUCINATION_PROMPT.template_vars})")
    print(f"[PASS] Bound {len(sample_records)} SHA-256 anchored records into strict prompt ({len(guarded_prompt)} chars)")
    print("[PASS] Sample context block injected:")
    for line in format_evidence_context(sample_records).splitlines():
        print(f"       {line}")