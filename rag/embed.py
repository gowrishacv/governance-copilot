"""Embed AI Act chunks with Ollama and upsert them into Qdrant."""
import os

import ollama
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from rag.chunking import Chunk

QDRANT_URL = os.environ.get("QDRANT_URL", "http://localhost:6333")
COLLECTION = os.environ.get("QDRANT_COLLECTION", "ai_act")
EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")


def get_client() -> QdrantClient:
    return QdrantClient(url=QDRANT_URL)


def embed_text(text: str) -> list[float]:
    client = ollama.Client(host=OLLAMA_URL)
    response = client.embeddings(model=EMBED_MODEL, prompt=text)
    return response["embedding"]


def ensure_collection(client: QdrantClient, vector_size: int) -> None:
    if client.collection_exists(COLLECTION):
        return
    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
    )


def embed_chunks(chunks: list[Chunk]) -> None:
    client = get_client()
    points = []
    for i, chunk in enumerate(chunks):
        vector = embed_text(chunk.text)
        if i == 0:
            ensure_collection(client, vector_size=len(vector))
        points.append(
            PointStruct(
                id=i,
                vector=vector,
                payload={
                    "article": chunk.article,
                    "title": chunk.title,
                    "text": chunk.text,
                },
            )
        )
    client.upsert(collection_name=COLLECTION, points=points)
