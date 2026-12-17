import pytest

from src.chunking import Chunk, chunk_file


def _assert_chunks_valid(
    content: str,
    chunks: list[Chunk],
    max_chunk_size: int,
    *,
    check_contiguous: bool = True,
) -> None:
    """Verify character bounds, text slices, size cap, and optional contiguity."""
    assert len(chunks) > 0
    for idx, chunk in enumerate(chunks):
        assert 0 <= chunk.start < chunk.end <= len(content)
        assert len(chunk.text) <= max_chunk_size
        assert content[chunk.start : chunk.end] == chunk.text
        if check_contiguous and idx > 0:
            assert chunks[idx - 1].end == chunk.start


def test_python_decorators_large_class_and_long_method() -> None:
    """Test decorators, class-body splitting, long methods, and oversized lines."""
    huge_line = "x = '" + ("a" * 350) + "'\n"
    code = (
        '"""Module docstring."""\n'
        "import sys\n\n"
        "@custom_decorator(option=True)\n"
        "def helper(value: int) -> int:\n"
        "    return value * 2\n\n"
        "class Engine:\n"
        '    """Engine docstring."""\n'
        "    def first_method(self) -> None:\n"
        + ("        step = 1\n" * 18)
        + "    def huge_method(self) -> None:\n"
        + huge_line
        + "    def last_method(self) -> None:\n"
        + "        return None\n"
    )
    max_size = 180
    chunks = chunk_file("vllm/core/engine.py", code, max_chunk_size=max_size)

    _assert_chunks_valid(code, chunks, max_size)

    helper_chunks = [c for c in chunks if "def helper(" in c.text]
    assert len(helper_chunks) == 1
    assert "@custom_decorator(option=True)" in helper_chunks[0].text

    assert any("class Engine:" in c.text for c in chunks)
    assert any("def first_method" in c.text for c in chunks)
    assert any("def last_method" in c.text for c in chunks)


def test_python_syntax_error_falls_back_cleanly() -> None:
    """Verify files with syntax errors still produce valid bounded chunks."""
    broken = "class Broken(:\n    pass\n" + ("val = 42\n" * 60)
    max_size = 90
    chunks = chunk_file("vllm/tests/bad_syntax.py", broken, max_chunk_size=max_size)

    _assert_chunks_valid(broken, chunks, max_size)


def test_markdown_and_text_docs_preserve_code_fences_and_merge() -> None:
    """Test headings, fenced blocks, paragraph/line splits, and small-chunk merging."""
    doc = (
        "# Overview\n\n"
        "Intro text.\n\n"
        "## Fenced Blocks\n\n"
        "```python\n"
        "## Inside triple backticks\n"
        "x = 1\n"
        "```\n\n"
        "~~~text\n"
        "### Inside tilde fence\n"
        "y = 2\n"
        "~~~\n\n"
        "## Detailed Guide\n\n"
        + ("Paragraph block with details. " * 12 + "\n\n") * 4
    )
    max_size = 220
    chunks = chunk_file("docs/serving/guide.md", doc, max_chunk_size=max_size)

    _assert_chunks_valid(doc, chunks, max_size)
    assert any("## Inside triple backticks" in c.text for c in chunks)
    assert any("### Inside tilde fence" in c.text for c in chunks)

    rst_text = "Title\n=====\n\n" + ("Some RST content.\n" * 20)
    rst_chunks = chunk_file("docs/index.txt", rst_text, max_chunk_size=120)
    _assert_chunks_valid(rst_text, rst_chunks, 120)


@pytest.mark.parametrize(
    ("file_path", "content", "max_chunk_size"),
    [
        ("vllm/empty.py", "", 2000),
        ("docs/empty.md", "", 2000),
        ("docs/readme.md", "hello world", 0),
        ("docs/readme.md", "hello world", -5),
        ("assets/logo.png", "\x89PNG\r\n\x1a\n", 2000),
        ("data/config.json", '{"a": 1}', 2000),
    ],
)
def test_empty_invalid_size_and_unsupported_extensions(
    file_path: str,
    content: str,
    max_chunk_size: int,
) -> None:
    """Verify degenerate inputs and non-target extensions return an empty list."""
    assert chunk_file(file_path, content, max_chunk_size=max_chunk_size) == []
