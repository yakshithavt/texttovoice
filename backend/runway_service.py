import os
import time
import uuid
import requests
from typing import Optional

RUNWARE_API_KEY = os.getenv("RUNWARE_API_KEY", "").strip()
RUNWARE_URL = "https://api.runware.ai/v1"

class RunwareError(Exception):
    pass

def _headers():
    if not RUNWARE_API_KEY:
        raise RunwareError("RUNWARE_API_KEY is missing. Put it in .env or environment variables.")
    return {
        "Authorization": f"Bearer {RUNWARE_API_KEY}",
        "Content-Type": "application/json",
    }

def submit_video(prompt: str, model: str, duration: int = 6, seed: Optional[int] = None) -> str:
    """
    Submit a videoInference task and return taskUUID.
    """
    task_uuid = str(uuid.uuid4())
    payload = [{
        "taskType": "videoInference",
        "taskUUID": task_uuid,
        "positivePrompt": prompt,
        "model": model,
        "duration": duration,
        "numberResults": 1,
        "deliveryMethod": "async",
    }]

    if seed is not None:
        payload[0]["seed"] = int(seed)

    r = requests.post(RUNWARE_URL, headers=_headers(), json=payload, timeout=60)
    if r.status_code >= 400:
        raise RunwareError(f"Runware submit error {r.status_code}: {r.text}")
    return task_uuid

def poll_video(task_uuid: str, timeout_s: int = 420) -> str:
    """
    Poll getResponse until we receive videoURL.
    """
    start = time.time()
    delay = 2

    while time.time() - start < timeout_s:
        payload = [{
            "taskType": "getResponse",
            "taskUUID": task_uuid
        }]

        r = requests.post(RUNWARE_URL, headers=_headers(), json=payload, timeout=60)
        if r.status_code >= 400:
            raise RunwareError(f"Runware poll error {r.status_code}: {r.text}")

        data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}

        # Success path
        for item in data.get("data", []):
            if item.get("taskUUID") == task_uuid and item.get("status") == "success":
                video_url = item.get("videoURL")
                if video_url:
                    return video_url

        # Failure path
        for err in data.get("errors", []):
            if err.get("taskUUID") == task_uuid:
                raise RunwareError(f"Runware failed: {err}")

        time.sleep(delay)
        delay = min(int(delay * 1.3), 8)

    raise RunwareError("Runware polling timed out.")
