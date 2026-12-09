import httpx

from app.core.errors import UpstreamError


class TEIEmbedder:
    """Hugging Face Text Embeddings Inference (docker-compose er `embeddings` service). Free, local, Bangla-o bojhe
    (multilingual-e5-small, 384 dimension). e5 model e "query: " / "passage: " prefix lage."""

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    async def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        prefix = "query: " if query else "passage: "
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                r = await client.post(f"{self.base_url}/embed", json={"inputs": [prefix + t for t in texts],
                                                                      "truncate": True})
                r.raise_for_status()
        except httpx.HTTPError as exc:
            raise UpstreamError("Embedding service is unavailable") from exc
        return r.json()
