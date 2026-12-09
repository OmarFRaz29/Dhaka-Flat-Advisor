"""Shob model ekhane import kora: Alembic ar Base.metadata shob table dekhte pay."""
from app.modules.auth.models import User  # noqa: F401
from app.modules.chat.models import Conversation, Message  # noqa: F401
from app.modules.flats.models import Flat  # noqa: F401
from app.modules.knowledge.models import KnowledgeChunk  # noqa: F401
