from pydantic import BaseModel, Field


class IngestRequest(BaseModel):
    source: str = Field(min_length=1, max_length=200)
    title: str = Field(min_length=1, max_length=200)
    text: str = Field(min_length=20)


class IngestResponse(BaseModel):
    source: str
    chunks: int


class SearchRequest(BaseModel):
    query: str = Field(min_length=2, max_length=500)
    top_k: int = Field(3, ge=1, le=10)


class ChunkHit(BaseModel):
    source: str
    title: str
    content: str
    score: float


class SearchResponse(BaseModel):
    found: bool          # false hole "knowledge base e kichu pawa jayni"
    results: list[ChunkHit]
