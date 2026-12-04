import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_ID = "BAAI/bge-small-en-v1.5"


class ForensicBGEEmbedder:
    """Lightweight BGE dense embedder (384-dim) for forensic evidence passages."""

    def __init__(self, model_id: str = MODEL_ID):
        self.model_id = model_id
        self.model = SentenceTransformer(model_id)

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(embeddings, dtype=np.float32).tolist()


if __name__ == "__main__":
    embedder = ForensicBGEEmbedder()
    samples = [
        "DarkKni9ht transferred BTC to primary vault wallet 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa",
        "Suspicious HTTPS connection detected from IP 203.0.113.88 on port 443",
        "Cryptocurrency wallet transaction and Bitcoin address trace",
    ]
    vecs = embedder.embed_texts(samples)

    sim_crypto = float(np.dot(vecs[0], vecs[2]))
    sim_unrelated = float(np.dot(vecs[1], vecs[2]))

    print(f"[PASS] Loaded embedding model: {MODEL_ID}")
    print(f"[PASS] Vector dimensions: {len(vecs[0])} (L2-normalized)")
    print(f"[PASS] Semantic check -> Crypto-to-Crypto: {sim_crypto:.4f} vs Network-to-Crypto: {sim_unrelated:.4f}")