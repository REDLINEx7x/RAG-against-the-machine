import torch


def generate_answer(prompt, model, tokenizer) -> str:

    messages = [
        {
            "role": "system",
            "content": (
                "You are a coding assistant. "
                "Answer using only the provided context."
            )
        },
        {
            "role": "user",
            "content": prompt
        }
    ]

    formatted_prompt = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False
    )

    model_inputs = tokenizer(
        [formatted_prompt],
        return_tensors="pt",
        add_special_tokens=False
    ).to(model.device)

    with torch.inference_mode():
        generated_ids = model.generate(
            **model_inputs,
            max_new_tokens=256,
            do_sample=False
        )

    output_ids = generated_ids[0][
        model_inputs.input_ids.shape[1]:
    ]

    answer = tokenizer.decode(
        output_ids,
        skip_special_tokens=True
    ).strip()

    return answer
