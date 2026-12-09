"""Local, free, kono download/API key lage na. Word + bigram hashing (bag-of-words).
Same shobder match kore, kintu arthe (meaning) bujhe na. Valo quality er jonno EMBEDDING_PROVIDER=openai."""
import hashlib
import math
import re

TOKEN = re.compile(r"[a-z0-9\u0980-\u09ff]+")
STOP = {"the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "is", "are", "be", "it", "this",
        "that", "with", "as", "at", "by", "from", "you", "your", "if", "ar", "ba", "er", "te", "ki", "ke"}


class HashEmbedder:
    def __init__(self, dim: int):
        self.dim = dim

    def _one(self, text: str) -> list[float]:
        tokens = [t for t in TOKEN.findall(text.lower()) if t not in STOP and len(t) > 1]
        feats = [(t, 1.0) for t in tokens] + [(f"{a}_{b}", 0.5) for a, b in zip(tokens, tokens[1:])]
        vec = [0.0] * self.dim
        for feat, weight in feats:
            h = int(hashlib.md5(feat.encode()).hexdigest(), 16)
            vec[h % self.dim] += weight if (h >> 64) & 1 else -weight    # signed hashing: collision noise kome
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    async def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        return [self._one(t) for t in texts]
