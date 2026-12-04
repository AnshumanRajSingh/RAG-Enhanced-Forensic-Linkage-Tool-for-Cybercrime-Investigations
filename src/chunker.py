import hashlib
from dataclasses import dataclass


@dataclass
class EvidenceChunk:
    chunk_id: str
    evidence_hash: str
    source_type: str
    chunk_index: int
    text: str


def compute_sha256(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def chunk_forensic_passage(
    text: str,
    source_type: str = "chat_log",
    chunk_size: int = 220,
    overlap: int = 40,
) -> list[EvidenceChunk]:
    """Splits a forensic passage into overlapping character windows anchored to its SHA-256 hash."""
    cleaned = " ".join(text.strip().split())
    evidence_hash = compute_sha256(cleaned)

    if len(cleaned) <= chunk_size:
        return [
            EvidenceChunk(
                chunk_id=f"{evidence_hash[:12]}_0",
                evidence_hash=evidence_hash,
                source_type=source_type,
                chunk_index=0,
                text=cleaned,
            )
        ]

    chunks: list[EvidenceChunk] = []
    start = 0
    idx = 0
    step = max(1, chunk_size - overlap)

    while start < len(cleaned):
        piece = cleaned[start : start + chunk_size].strip()
        if piece:
            chunks.append(
                EvidenceChunk(
                    chunk_id=f"{evidence_hash[:12]}_{idx}",
                    evidence_hash=evidence_hash,
                    source_type=source_type,
                    chunk_index=idx,
                    text=piece,
                )
            )
            idx += 1
        start += step

    return chunks


if __name__ == "__main__":
    sample_passage = (
        "DarkKni9ht confirmed transfer of 4.25 BTC from mixer endpoint to primary vault wallet "
        "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa at 02:14 UTC. Subsequent session logs show outbound "
        "SSH tunnel routed through relay node 203.0.113.88 before key rotation."
    )
    chunks = chunk_forensic_passage(sample_passage, source_type="forensic_report", chunk_size=140, overlap=30)

    print(f"[PASS] Parent evidence SHA-256: {chunks[0].evidence_hash[:16]}...")
    print(f"[PASS] Generated {len(chunks)} overlapping chunks (size=140, overlap=30)")
    for c in chunks:
        print(f"       -> {c.chunk_id} | len={len(c.text)} | \"{c.text[:55]}...\"")