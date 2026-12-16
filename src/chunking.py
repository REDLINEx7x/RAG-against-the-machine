import ast

def chunk_file(file_path: str, content: str, max_chunk_size: int = 2000) -> list[Chunk]:
    if not content :
        return []
    if max_chunk_size <= 0:
        return []
    chunks = []
    if file_path.endswith(".py"):
        pass
    elif file_path.endswith(".md", ".txt"):
        sections = find_sections(content)
        pieces: list[tuple[int, int]] = []
        for s, e in sections:
            pieces.extend(split_large_section(content, s, e, max_chunk_size))
        for start, end in merge_sections(pieces, max_chunk_size):
            chunks.append(
                Chunk(
                    file_path=file_path,
                    text=content[start:end],
                    start=start,
                    end=end,
                )
            )
    else:
        pass

    return chunks

def find_sections(content: str) -> list[tuple[int, int]]:

    sections = []
    section_start = 0
    offset = 0
    inside_code_block = False

    for line in content.splitlines(keepends=True):
        start = offset
        offset += len(line)

        stripped = line.strip()

        if stripped.startswith("```"):
            inside_code_block = not inside_code_block
            continue

        if inside_code_block:
            continue

        if line.startswith(("# ", "## ", "### ", "#### ")):
            if start > section_start:
                sections.append((section_start, start))

            section_start = start
    if section_start < len(content):
        sections.append((section_start, len(content)))

    return sections


def merge_sections(
    sections: list[tuple[int, int]],
    max_chunk_size: int
) -> list[tuple[int, int]]:
    if not sections:
        return []

    merged: list[tuple[int, int]] = []
    curr_start, curr_end = sections[0]

    for start, end in sections[1:]:
        if end - curr_start <= max_chunk_size:
            curr_end = end
        else:
            merged.append((curr_start, curr_end))
            curr_start, curr_end = start, end

    merged.append((curr_start, curr_end))
    return merged

def _split_by_separator(
    content: str, start: int, end: int, sep: str
) -> list[tuple[int, int]]:

    spans: list[tuple[int, int]] = []
    pos = start
    sep_len = len(sep)
    while pos < end:
        idx = content.find(sep, pos, end)
        if idx == -1:
            spans.append((pos, end))
            break
        next_pos = idx + sep_len
        spans.append((pos, next_pos))
        pos = next_pos
    return spans


def split_large_section(
    content: str, start: int, end: int, max_chunk_size: int
) -> list[tuple[int, int]]:

    if end - start <= max_chunk_size:
        return [(start, end)]

    # Level 1: split by paragraphs (\n\n) and merge neighbors
    para_spans = _split_by_separator(content, start, end, "\n\n")
    merged_paras = merge_sections(para_spans, max_chunk_size)

    result: list[tuple[int, int]] = []
    for p_start, p_end in merged_paras:
        if p_end - p_start <= max_chunk_size:
            result.append((p_start, p_end))
            continue

        # Level 2: split oversized paragraph by lines (\n) and merge neighbors
        line_spans = _split_by_separator(content, p_start, p_end, "\n")
        merged_lines = merge_sections(line_spans, max_chunk_size)

        for l_start, l_end in merged_lines:
            if l_end - l_start <= max_chunk_size:
                result.append((l_start, l_end))
                continue

            # Level 3: hard slice a single line longer than max_chunk_size
            for i in range(l_start, l_end, max_chunk_size):
                result.append((i, min(i + max_chunk_size, l_end)))

    return result
