def build_steps(answer):

    prompt = f"""
    Convert this text into STRICT VIDEO STEPS.
    Do not miss ANY detail.

    Text:
    {answer}

    Output JSON:
    step_id
    title
    narration
    ai_prompt (for runway)
    """

    # Call GPT here to structure
    structured = call_gpt(prompt)

    return structured
