"""One-off script: chunk the AI Act corpus and load it into Qdrant.

Usage: python -m rag.ingest [data/raw/ai_act_text]
"""
import sys
from pathlib import Path

from rag.chunking import chunk_ai_act_text
from rag.embed import embed_chunks

DEFAULT_SOURCE_DIR = Path("data/raw/ai_act_text")


def ingest(source_dir: Path) -> int:
    chunks = []
    for txt_file in sorted(source_dir.glob("*.txt")):
        chunks.extend(chunk_ai_act_text(txt_file.read_text()))
    if not chunks:
        print(f"No .txt files found under {source_dir}")
        return 0
    embed_chunks(chunks)
    print(f"Ingested {len(chunks)} article chunks from {source_dir}")
    return len(chunks)


if __name__ == "__main__":
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SOURCE_DIR
    ingest(source)
