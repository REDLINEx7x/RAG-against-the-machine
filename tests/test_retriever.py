import json
import tempfile
from pathlib import Path
from typing import List
from src.retriever import load_index, search, search_dataset


def test_load_index():
    """Test loading BM25 index and metadata."""
    retriever, metadata = load_index()

    print("\n=== TEST 1: LOAD INDEX ===")
    print(f"BM25 loaded: {retriever is not None}")
    print(f"Total chunks: {len(metadata)}")

    assert retriever is not None
    assert len(metadata) > 0
    print("PASS: Index loaded successfully")


def test_search():
    """Test retrieving sources for a single question."""
    print("\n=== TEST 2: SEARCH ===")

    retriever, metadata = load_index()

    query = "How does vLLM handle model scheduling?"
    sources = search(query, retriever, metadata, k=5)

    print(f"Query: {query}")
    print(f"Retrieved sources: {len(sources)}")

    assert len(sources) <= 5

    for i, source in enumerate(sources, 1):
        print(f"\nSource {i}:")
        print(f"  File: {source.file_path}")
        print(f"  Start: {source.first_character_index}")
        print(f"  End: {source.last_character_index}")

        assert source.first_character_index >= 0
        assert source.last_character_index > source.first_character_index
        assert (
            source.last_character_index
            - source.first_character_index
        ) <= 2000

        # Verify source offsets against original file.
        path = Path(source.file_path)
        assert path.is_file(), f"Missing source file: {path}"

        with path.open("r", encoding="utf-8", newline="") as file:
            content = file.read()

        assert source.last_character_index <= len(content)

    print("\nPASS: Search results are valid")


def test_edge_cases():
    """Test empty queries and invalid k values."""
    print("\n=== TEST 3: EDGE CASES ===")

    retriever, metadata = load_index()

    assert search("", retriever, metadata, 5) == []
    assert search("   ", retriever, metadata, 5) == []
    assert search("hello", retriever, metadata, 0) == []
    assert search("hello", retriever, metadata, -1) == []
    assert search(123, retriever, metadata, 5) == []

    print("PASS: Edge cases handled")


def test_search_dataset():
    """Test dataset search and JSON output."""
    print("\n=== TEST 4: SEARCH DATASET ===")

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        dataset_path = temp_path / "test_questions.json"
        output_dir = temp_path / "results"

        questions = {
            "rag_questions": [
                {
                    "question_id": "q1",
                    "question": "What is vLLM?"
                },
                {
                    "question_id": "q2",
                    "question": "Where is the scheduler implemented?"
                },
                {
                    "question_id": "q3",
                    "question": "How does model configuration work?"
                }
            ]
        }

        dataset_path.write_text(
            json.dumps(questions, indent=2),
            encoding="utf-8"
        )

        search_dataset(
            dataset_path=str(dataset_path),
            k=5,
            save_directory=str(output_dir)
        )

        output_file = output_dir / dataset_path.name

        assert output_file.is_file(), "Output JSON was not created"

        output_data = json.loads(
            output_file.read_text(encoding="utf-8")
        )

        assert output_data["k"] == 5
        assert len(output_data["search_results"]) == 3

        for result in output_data["search_results"]:
            assert "question_id" in result
            assert "question" in result
            assert "retrieved_sources" in result
            assert len(result["retrieved_sources"]) <= 5

        print(f"Output file: {output_file}")
        print("PASS: Dataset search and JSON output")


if __name__ == "__main__":
    test_load_index()
    test_search()
    test_edge_cases()
    test_search_dataset()

    print("\nALL RETRIEVER TESTS PASSED!")
