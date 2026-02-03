import uuid
import subprocess
from pathlib import Path
from typing import List
import requests

RENDERS_DIR = Path("renders")
RENDERS_DIR.mkdir(exist_ok=True)

def _download(url: str, dest: Path) -> None:
    with requests.get(url, stream=True, timeout=180) as r:
        r.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 256):
                if chunk:
                    f.write(chunk)

def stitch_mp4(clip_urls: List[str]) -> str:
    """
    Returns the public path for the stitched video:
    /renders/<job>/final.mp4
    """
    if not clip_urls:
        raise ValueError("No clips to stitch.")

    job_id = uuid.uuid4().hex[:10]
    job_dir = RENDERS_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    local_files = []
    for i, url in enumerate(clip_urls, start=1):
        fp = job_dir / f"clip_{i:02d}.mp4"
        _download(url, fp)
        local_files.append(fp)

    concat_file = job_dir / "concat.txt"
    with open(concat_file, "w", encoding="utf-8") as f:
        for fp in local_files:
            f.write(f"file '{fp.as_posix()}'\n")

    out_file = job_dir / "final.mp4"

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", concat_file.as_posix(),
        "-c", "copy",
        out_file.as_posix(),
    ]

    subprocess.run(cmd, check=True)
    return f"/renders/{job_id}/final.mp4"
   