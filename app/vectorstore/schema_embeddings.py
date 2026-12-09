"""Schema metadata and anti-pattern indexing/retrieval for RAG context."""

import json
from typing import Any

from app.sql.patterns.library import load_pattern_catalog
from app.vectorstore.chroma_client import ChromaStore


def index_schema_metadata(store: ChromaStore, schema_data: dict[str, Any]) -> int:
    """Upsert table schema metadata documents into Chroma for retrieval."""
    tables = schema_data.get("tables", {})
    if not tables:
        return 0

    collection = store.get_or_create_collection("schema_metadata")
    ids: list[str] = []
    documents: list[str] = []
    metadatas: list[dict[str, str]] = []

    dialect = str(schema_data.get("dialect", "mysql"))
    for table_name, details in tables.items():
        ids.append(f"{dialect}:{table_name}")
        documents.append(f"Table {table_name} ({dialect}): {json.dumps(details)}")
        metadatas.append({"dialect": dialect, "table": table_name})

    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
    return len(ids)


def seed_pattern_library(store: ChromaStore) -> int:
    """Upsert known SQL anti-patterns into Chroma for semantic lookup."""
    catalog = load_pattern_catalog()
    if not catalog:
        return 0

    collection = store.get_or_create_collection("sql_patterns")
    ids = list(catalog.keys())
    documents = [
        f"{p['name']}: {p['description']} Recommendation: {p['recommendation']}"
        for p in catalog.values()
    ]
    metadatas = [{"pattern_id": pid, "severity": catalog[pid]["severity"]} for pid in ids]
    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
    return len(ids)
