import json
from pathlib import Path
from .models import (
        MinimalSource,
        RagDataset,
        StudentSearchResults,
        AnsweredQuestion,
    )


def calculate_iou(
    start1: int,
    end1: int,
    start2: int,
    end2: int
) -> float:

    intersection = max(
        0,
        min(end1, end2) - max(start1, start2)
    )

    length1 = end1 - start1
    length2 = end2 - start2

    union = length1 + length2 - intersection

    if union <= 0:
        return 0.0

    return intersection / union


def matching_source(
    retrieved_src: MinimalSource,
    real_src: MinimalSource
) -> bool:

    if retrieved_src.file_path != real_src.file_path:
        return False

    f1 = retrieved_src.first_character_index
    e1 = retrieved_src.last_character_index

    f2 = real_src.first_character_index
    e2 = real_src.last_character_index

    iou = calculate_iou(f1, e1, f2, e2)

    return iou >= 0.05


def calculate_recall(
    real_source: list[MinimalSource],
    retrieved_src: list[MinimalSource]
) -> float:

    if not real_source or not retrieved_src:
        return 0.0

    match = 0

    for item in real_source:
        for i in retrieved_src:
            if matching_source(i, item):
                match += 1
                break

    recall = match / len(real_source)

    return recall


def evaluate(
        student_search_results_path: str,
        dataset_path: str
    ) -> None:

    with open(dataset_path, "r", encoding="utf-8")as file:
        data = json.load(file)
    with open(student_search_results_path, "r", encoding="utf-8") as file:
        search = json.load(file)
    
    dataset = RagDataset.model_validate(data)
    student_search = StudentSearchResults.model_validate(search)

    results_by_id = {
        result.question_id: result
        for result in student_results.search_results
        }

    total = 0.0
    count = 0  
    for question in dataset.rag_questions:

        if not isinstance(question, AnsweredQuestion):
            continue

        if not question.sources:
            continue

        result = results_by_id.get(question.question_id)
        if result is None:
            recall = 0.0
        else:
            recall = calculate_recall(
                question.sources,
                result.retrieved_sources[:student_results.k]
            )
        count += 1
        total_recall += recall
    
    average_recall = total_recall / count if count else 0.0
    print(f"Total evaluated questions: {count}")
    print(f"Recall@{student_results.k}: {average_recall:.2%}")
