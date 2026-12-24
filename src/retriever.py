from .indexing import tokenizer
from pathlib import Path
import bm25s
import json
from .models import MinimalSource

import json
from pathlib import Path

import bm25s

from .models import MinimalSource


def load_index(
    index_path: str = "data/processed"
) -> tuple[bm25s.BM25, list[MinimalSource]]:
    """Load the BM25 index and chunk metadata."""
    idx_path = Path(index_path)

    bm25_path = idx_path / "bm25_index"
    chunk_path = idx_path / "chunks.json"

    if not bm25_path.is_dir():
        raise FileNotFoundError(
            f"BM25 index not found: {bm25_path}"
        )

    if not chunk_path.is_file():
        raise FileNotFoundError(
            f"Metadata not found: {chunk_path}"
        )

    retriever = bm25s.BM25.load(str(bm25_path))

    with chunk_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    metadata = [
        MinimalSource.model_validate(item)
        for item in data
    ]

    return retriever, metadata

def search(
        query: str,
        retriever: bm25s.BM25,
        metadata: list[dict],
        k: int = 5
    ) -> list[MinimalSource]:

    if not isinstance(query, str):
        return []
    if not isinstance(k, int):
        return []
    if not query or k <= 0 or not metadata:
        return []
    k = min(k, len(metadata))


    q_tokens = tokenizer(query)
    if not q_tokens:
        return []
    retriever = bm25s.BM25.load(
        "data/processed/bm25_index"
        )
    results, scores = retriever.retrieve([tokens], k=k,  show_progress=False)

    sources = []
    for doc_id, score in zip(results[0], scores[0]):
        if score <= 0:
            continue
    for doc_id in results[0]:
        chunk = metadata[int(doc_id)]
        sources.append(chunk)

    return sources
