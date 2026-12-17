import hashlib
import math
import re
from typing import List
import numpy as np

from app.core.config import get_settings


class EmbeddingService:
    """Configurable embedding provider with OpenAI and deterministic local fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.dimension = self.settings.EMBEDDING_DIMENSION

    def embed_text(self, text: str) -> List[float]:
        if self.settings.LLM_PROVIDER == "openai" and self.settings.OPENAI_API_KEY:
            try:
                from langchain_openai import OpenAIEmbeddings

                client = OpenAIEmbeddings(
                    model=self.settings.OPENAI_EMBEDDING_MODEL,
                    api_key=self.settings.OPENAI_API_KEY,
                )
                vec = client.embed_query(text)
                if len(vec) == self.dimension:
                    return vec
                # Project or pad if model dim differs from configured DB vector dim
                arr = np.zeros(self.dimension, dtype=float)
                limit = min(len(vec), self.dimension)
                arr[:limit] = vec[:limit]
                norm = np.linalg.norm(arr)
                return (arr / norm).tolist() if norm > 0 else arr.tolist()
            except Exception:
                # Fall back safely if provider call fails
                pass
        return self._local_embed(text)

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        return [self.embed_text(t) for t in texts]

    def _local_embed(self, text: str) -> List[float]:
        """Deterministic normalized bag-of-words + character-trigram hash embedding."""
        vec = np.zeros(self.dimension, dtype=np.float64)
        tokens = re.findall(r"[a-z0-9]+", text.lower())
        if not tokens:
            return vec.tolist()

        for tok in tokens:
            digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dimension
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign * 2.0

            if len(tok) >= 3:
                for i in range(len(tok) - 2):
                    tri = tok[i : i + 3]
                    tdig = hashlib.blake2b(tri.encode("utf-8"), digest_size=4).digest()
                    tidx = int.from_bytes(tdig, "little") % self.dimension
                    vec[tidx] += 0.5

        norm = math.sqrt(float(np.dot(vec, vec)))
        if norm > 0:
            vec = vec / norm
        return vec.tolist()


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    va = np.asarray(a, dtype=np.float64)
    vb = np.asarray(b, dtype=np.float64)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.0
    return float(np.dot(va, vb) / denom)
