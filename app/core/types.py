from sqlalchemy import JSON
from sqlalchemy.types import TypeDecorator

from app.core.config import settings


class EmbeddingType(TypeDecorator):
    """PostgreSQL e pgvector er vector(N) column. SQLite e (local dev) JSON list."""
    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from pgvector.sqlalchemy import Vector
            return dialect.type_descriptor(Vector(settings.embedding_dim))
        return dialect.type_descriptor(JSON())

    def process_result_value(self, value, dialect):
        return None if value is None else [float(x) for x in value]
