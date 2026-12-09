import httpx

from app.core.errors import UpstreamError


class OpenAIEmbedder:
    """OpenAI-compatible /embeddings API (OpenAI ba onno provider)."""

    def __init__(self, api_key: str, base_url: str, model: str, dim: int):
        self.api_key, self.base_url, self.model, self.dim = api_key, base_url.rstrip("/"), model, dim

    async def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                r = await client.post(f"{self.base_url}/embeddings",
                                      headers={"Authorization": f"Bearer {self.api_key}"},
                                      json={"model": self.model, "input": texts, "dimensions": self.dim})
                r.raise_for_status()
        except httpx.HTTPError as exc:
            raise UpstreamError("Embedding service is unavailable") from exc
        return [item["embedding"] for item in r.json()["data"]]
