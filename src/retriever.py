import json
import bm25s
from pathlib import Path
from tqdm import tqdm
from .indexing import tokenizer
from .models import (
    RagDataset,
    MinimalSource,
    MinimalSearchResults,
    StudentSearchResults,
)
from typing import List


def load_index(
        index_path: str = "data/processed"
        ) -> tuple[bm25s.BM25, list[MinimalSource]]:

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
        metadata: list[MinimalSource],
        k: int = 5
    ) -> list[MinimalSource]:

    if not isinstance(query, str):
        return []
    if not query or k <= 0 or not metadata:
        return []
    k = min(k, len(metadata))


    q_tokens = tokenizer(query)
    if not q_tokens:
        return []
    #retriever = bm25s.BM25.load(
    #    "data/processed/bm25_index"
    #    )
    results, scores = retriever.retrieve([q_tokens], k=k,  show_progress=False)

    sources = []
    #for doc_id, score in zip(results[0], scores[0]):
    #    if score <= 0:
    #        continue
    for doc_id in results[0][:k]:
        chunk = metadata[int(doc_id)]
        sources.append(chunk)

    return sources



def search_dataset(
        dataset_path: str,
        k: int,
        save_directory: str,
        index_path: str = "data/processed"
    ) -> None:

    path = Path(dataset_path)

    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {dataset_path}")
    if type(k) is not int or k <= 0:
        raise ValueError("k must be a positive integer")

    results = []
    data_dict = {}
    with path.open("r", encoding="utf-8") as file:
        data_dict = json.load(file)

    dataset = RagDataset.model_validate(data_dict)
    retriever, metadata = load_index(index_path)

    for question in tqdm(dataset.rag_questions):
        sources = search(
            question.question,
            retriever,
            metadata,
            k
        )
        results.append(
            MinimalSearchResults(
                question_id=question.question_id,
                question=question.question,
                retrieved_sources=sources
            )
        )

    output = StudentSearchResults(
        search_results=results,
        k=k
    )

    output_dir = Path(save_directory)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / Path(dataset_path).name
    output_file.write_text(
        output.model_dump_json(indent=2),
        encoding="utf-8"
    )
