from .indexing import load_file
from .retrieve import load_index, search
from .context import get_context
from .loadmodel import load_model
from .generate import generate_answer
from .models import StudentSearchResults, StudentSearchResultsAndAnswer
def answer(
        question: str,
        k: int = 5,
        index_path: str = "data/processed"
    ) -> str:

    retriever, metadata = load_index(index_path)
    sources = search(question, retriever, metadata, k=5)
    context = get_context(sources)
    prompt = build_prompt(question, context)
    model, tokenizer = load_model()
    answer = generate_answer(prompt, model, tokenizer)

    return answer


def answer_dataset(
        student_search_results_path: str,
        save_directory: str
    ) -> None:
    try:
        path = Path(student_search_results_path)
    except FileNotFoundError as e:
        print(f"ERROR {e}")
    if not path.is_file():
        raise FileNotFoundError("")

    with open(path, "r", encoding="utf-8") as file:
        content = json.load(file)
    student_res = StudentSearchResults.model_validate(content)
    model, tokenizer = load_model()
    final_results= []
    for res in student_res.search_results:

        context = get_context(res.retrieved_sources)
        prompt = build_prompt(res.question, context)
        answer_txt = generate(prompt, model, tokenizer)
        final_results.append(MinimalAnswer(
            question_id=res.question_id,
            question=res.question,
            retrieved_sources=resretrieved_sources,
            answer=answer_txt
        ))
    StudentSearchResultsAndAnswer(search_results=final_results, k=student_res.k)


    