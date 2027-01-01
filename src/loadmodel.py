from transformers import (
    AutoTokenizer,
    AutoModelForCausalLM,
)


def load_model():
    model_name = "Qwen/Qwen3-0.6B"

    tokenizer = AutoTokenizer.from_pretrained(model_name)

    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        dtype="auto",
        device_map="auto"
    )

    model.eval()

    return model, tokenizer


