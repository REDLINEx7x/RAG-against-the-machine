import fire

from .indexing import build_index
from .retriever import search_dataset


def index(
    root_path: str = "data/raw",
    output_path: str = "data/processed",
    max_chunk_size: int = 2000
) -> None:
    build_index(
        root_path=root_path,
        output_path=output_path,
        max_chunk_size=max_chunk_size
    )


def main() -> None:
    fire.Fire({
        "index": index,
        "search_dataset": search_dataset,
    })


if __name__ == "__main__":
    main()
