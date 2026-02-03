import re
from typing import List, Dict

def normalize_text(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())

def answer_to_steps(answer: str, max_steps: int = 10) -> List[str]:
    """
    Extract steps from answer. Works with:
    - numbered lists
    - bullet lists
    - fallback sentence chunking
    """
    answer = (answer or "").strip()
    if not answer:
        return []

    # Try numbered list split
    numbered = re.split(r"\n\s*(?:\d+[\.\)]\s+)", "\n" + answer)
    numbered = [normalize_text(p) for p in numbered if normalize_text(p)]

    # Try bullet split
    if len(numbered) <= 1:
        bullets = re.split(r"\n\s*[-•]\s+", "\n" + answer)
        bullets = [normalize_text(p) for p in bullets if normalize_text(p)]
        parts = bullets
    else:
        parts = numbered

    # Fallback: sentences grouped
    if len(parts) <= 1:
        sentences = re.split(r"(?<=[.!?])\s+", normalize_text(answer))
        sentences = [s for s in sentences if s]
        parts = [" ".join(sentences[i:i+2]) for i in range(0, len(sentences), 2)]

    return parts[:max_steps]

def build_video_prompts(steps: List[str], topic_hint: str = "") -> List[Dict]:
    """
    Creates strong text-to-video prompts (fully AI moving visuals)
    """
    style = (
        "Ultra-realistic fully AI-generated moving video, instructional demo style, "
        "clear camera motion, realistic hands/tools, labeled overlays with arrows, "
        "high detail, 16:9, no skipping details."
    )

    prompts = []
    for i, step in enumerate(steps, start=1):
        prompt_text = (
            f"{style} "
            f"Topic: {topic_hint}. "
            f"Scene shows ONLY Step {i} exactly: {step}. "
            f"Show the action visually. Include on-screen text for key values or warnings."
        )
        prompts.append({
            "step_id": i,
            "step_text": step,
            "video_prompt": prompt_text
        })
    return prompts

def coverage_check(answer: str, steps: List[str]) -> Dict:
    """
    Lightweight coverage check:
    - checks if significant lines/keywords appear in steps
    This is not perfect, but helps reduce skipping.
    """
    answer_norm = normalize_text(answer).lower()
    steps_norm = " ".join([normalize_text(s).lower() for s in steps])

    # Extract "detail tokens" (numbers, voltage, mm, psi, etc.)
    tokens = set(re.findall(r"\b\d+(?:\.\d+)?\b|\bmm\b|\bpsi\b|\bv\b|\bvolt\b", answer_norm))
    missing = [t for t in tokens if t and t not in steps_norm]

    return {
        "token_count": len(tokens),
        "missing_tokens": missing[:50]
    }
