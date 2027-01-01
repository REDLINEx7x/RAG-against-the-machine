from .models import MinimalSource
from .indexing import load_file

def get_context(sources: list[MinimalSource]):

    all = []
    for src in sources:

        content = load_file(src.file_path)
        start = src.first_character_index
        end = src.last_character_index
        if start >= 0 and end <= len(content) and start < end:

            text = content[start:end]
            source_text = f"[Source: {src.file_path}]\n{text}"
            all_context.append(source_text)

    string = "\n\n".join(all_context)

    return string

def build_prompt(question: str, context: str) -> str:

    return (
        "You are a coding assistant.\n"
        "Answer using only the provided context.\n"
        "If the context is insufficient, say you don't know.\n\n"
        f"Context:\n{context}\n\n"
        f"Question:\n{question}\n\n"
        "Answer:"
    )


