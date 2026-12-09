"""ChromaDB client wrapper with safe local persistence."""

from typing import Any

from app.config import Settings, get_settings


class ChromaStore:
    """Lazy wrapper around chromadb.PersistentClient."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._client: Any = None

    def get_client(self) -> Any:
        """Return or initialize a persistent ChromaDB client."""
        if self._client is None:
            import chromadb

            self._client = chromadb.PersistentClient(path=self._settings.chroma_persist_dir)
        return self._client

    def get_or_create_collection(self, name: str) -> Any:
        """Fetch or create a named Chroma collection."""
        return self.get_client().get_or_create_collection(name=name)
