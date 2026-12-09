from typing import Protocol


class EmbeddingClient(Protocol):
    async def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        """query=True: user er proshno. False: document chunk (kichu model e dui rokom prefix lage)."""
