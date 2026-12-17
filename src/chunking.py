import ast
from src.models import Chunk

def chunk_file(file_path: str, content: str, max_chunk_size: int = 2000) -> list[Chunk]:
    if not content :
        return []
    if max_chunk_size <= 0:
        return []
    chunks = []
    pieces: list[tuple[int, int]] = []
    if file_path.endswith(".py"):
        blocks = find_python_blocks(content, max_chunk_size)
        for s, e in blocks:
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
    elif file_path.endswith((".md", ".txt")):
        sections = find_sections(content)
        #pieces: list[tuple[int, int]] = []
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


def _node_start_line(node: ast.AST) -> int:
    decorators = getattr(node, "decorator_list", None)
    if decorators:
        return int(decorators[0].lineno)
    return int(getattr(node, "lineno", 1))


def find_python_blocks(content, max_chunk_size):

    try:
        tree = ast.parse(content)
    except (ValueError, SyntaxError, TypeError):
        return [(0, len(content))]
    line_starts = _get_line_starts(content)
    blocks: list[tuple[int, int]] = []
    follow = 0
    for node in tree.body:
        start_line = _node_start_line(node)
        node_start = line_starts[start_line - 1]
        node_end = line_starts[node.end_lineno]
        if node_start > follow:
            blocks.append((follow, node_start))
        if isinstance(node, ast.ClassDef) and node_end - node_start > max_chunk_size:
            sec_follow = node_start
            for child in node.body:
                child_start_line = _node_start_line(child)
                ch_start = line_starts[child_start_line - 1]
                ch_end = line_starts[child.end_lineno]
                if  ch_start > sec_follow:
                    blocks.append((sec_follow, ch_start))
                blocks.append((ch_start, ch_end))
                sec_follow = ch_end
            if sec_follow < node_end:
                blocks.append((sec_follow, node_end))
        else:
            blocks.append((node_start, node_end))
        follow = node_end
    if follow < len(content):
        blocks.append((follow, len(content)))
    return blocks

def _get_line_starts(content):

    line_start = [0]
    offset = 0
    for line in content.splitlines(keepends=True):
        offset += len(line)
        line_start.append(offset)

    return line_start
