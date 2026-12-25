import re
from pathlib import Path
from .chunking import chunk_file
import bm25s

def discover_files(root_path: str):

    paths = []
    path = Path(root_path)
    if not path.exists() or not path.is_dir():
        raise FileNotFoundError(
            f"Directory not found: {root_path}"
        )

    for p in path.rglob("*"):
        if p.is_file():
            if p.is_file() and p.suffix.lower() in (".py", ".md", ".txt"):
                paths.append(p.as_posix())


    return sorted(paths)


def load_file(file_path: str) -> str:


    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"file not found {file_path}")
    if psth.is_file:
        with open(path, "r", encoding="utf-8", newline="") as file:
            content = file.read()

    return content


def build_index(
        root_path: str = "data/raw",
        output_path: str = "data/processed",
        max_chunk_size: int = 2000
    ) -> None:


    chunk_data = []
    tokens = []
    paths = discover_files(root_path)
    for path in paths:

        content = load_file(path)
        chunks = chunk_file(path, content, max_chunk_size)
        for chunk in chunks:
            chunk_data.append({
                "file_path": chunk.file_path,
                "first_character_index": chunk.first_character_index,
                "last_character_index": chunk.last_character_index,
            })
            tokens.append(tokenize(chunk.text))

    if not tokens:
        return

    retriever = bm25s.BM25()
    retriever.index(tokens)
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    file = open("chunks.json")








def tokenizer(text: str) -> list[str]:
    """Tokenize text for BM25 search with code-aware splitting."""
    tokens: list[str] = []

    identifiers = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text)

    for identifier in identifiers:
        tokens.append(identifier.lower())

        # Split CamelCase before lowercasing
        camel_split = re.sub(
            r"([A-Z]+)([A-Z][a-z])", r"\1 \2", identifier
        )
        camel_split = re.sub(
            r"([a-z0-9])([A-Z])", r"\1 \2", camel_split
        )

        # Split snake_case and CamelCase parts
        parts = re.split(r"[_\s]+", camel_split)

        if len(parts) > 1:
            for part in parts:
                if part:
                    tokens.append(part.lower())

    return tokens



