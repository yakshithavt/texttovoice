import os
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

from stepper import answer_to_steps, build_video_prompts, coverage_check
from runway_service import submit_video, poll_video, RunwareError
from stitcher import stitch_mp4

load_dotenv()

app = FastAPI()
app.mount("/renders", StaticFiles(directory="renders"), name="renders")

DEFAULT_RUNWARE_MODEL = os.getenv("RUNWARE_MODEL", "klingai:5@3")  # can change later

class AskReq(BaseModel):
    question: str

class AskRes(BaseModel):
    answer: str

class DemoReq(BaseModel):
    answer_text: str
    topic_hint: str = "Instructional demo"
    max_steps: int = 8
    seconds_per_step: int = 6
    runware_model: str = DEFAULT_RUNWARE_MODEL

class DemoRes(BaseModel):
    steps: list
    clip_urls: list
    final_video_url: str
    coverage: dict

def generate_text_answer(question: str) -> str:
    """
    Option A: Use OpenAI (if OPENAI_API_KEY set) - you can add later.
    Option B: Placeholder answer (works immediately).
    """
    # If you want OpenAI integration later, tell me and I’ll plug it in cleanly.
    # For now, we return a structured answer so steps become good videos.
    return (
        f"Repair guide for: {question}\n"
        "1) Diagnose the issue: starting, misfire, overheating, brakes, chain noise.\n"
        "2) Safety: ignition OFF, bike stable on stand, gloves on.\n"
        "3) Battery: measure with multimeter, ~12.6V is healthy; if below ~12.4V charge/replace; tighten terminals.\n"
        "4) Fuse & relay: check fuse box for blown fuse; check starter relay click and wiring.\n"
        "5) Spark plug: remove, inspect (brown normal, black rich, wet fuel issue, white lean); clean/replace and set correct gap.\n"
        "6) Air filter: open airbox, clean/replace; re-oil foam filter lightly.\n"
        "7) Fuel system: verify fuel flow, fuel line, carb jet cleaning or injector cleaning concept for EFI.\n"
        "8) Oil: warm engine briefly, drain oil, replace filter, refill recommended grade.\n"
        "9) Chain: clean, lube, adjust slack about 25–30 mm, align rear wheel marks.\n"
        "10) Brakes: inspect pad thickness, check fluid/cable free play, ensure firm lever feel.\n"
        "11) Tighten bolts: engine mounts, handlebar clamps, footrest mounts using torque wrench.\n"
        "12) Final test: start engine, check leaks, lights, brakes, smooth chain; short test ride.\n"
    )

@app.post("/ask", response_model=AskRes)
def ask(req: AskReq):
    q = (req.question or "").strip()
    if not q:
        raise HTTPException(status_code=400, detail="question is required")
    answer = generate_text_answer(q)
    return AskRes(answer=answer)

@app.post("/generate-demo", response_model=DemoRes)
def generate_demo(req: DemoReq):
    answer = (req.answer_text or "").strip()
    if not answer:
        raise HTTPException(status_code=400, detail="answer_text is required")

    steps = answer_to_steps(answer, max_steps=req.max_steps)
    if not steps:
        raise HTTPException(status_code=400, detail="Could not extract steps from answer_text")

    coverage = coverage_check(answer, steps)

    # Build per-step prompts
    prompt_items = build_video_prompts(steps, topic_hint=req.topic_hint)

    clip_urls = []
    try:
        for item in prompt_items:
            task_uuid = submit_video(
                prompt=item["video_prompt"],
                model=req.runware_model,
                duration=req.seconds_per_step,
                seed=100 + item["step_id"]
            )
            url = poll_video(task_uuid)
            clip_urls.append(url)
    except RunwareError as e:
        raise HTTPException(status_code=500, detail=str(e))

    # Stitch clips to one MP4
    final_url = stitch_mp4(clip_urls)

    return DemoRes(
        steps=steps,
        clip_urls=clip_urls,
        final_video_url=final_url,
        coverage=coverage
    )
