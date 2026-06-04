"""Download the demo video and extract keyframes + transcript for Claude to watch."""
from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from gverify import DEFAULT_MAX_FRAMES

_SCALE = "scale=-2:'min(720,ih)'"


@dataclass(frozen=True)
class VideoResult:
    ok: bool
    frames: list[str] = field(default_factory=list)
    transcript: str = ""
    message: str = ""


def _run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, capture_output=True)


def _download(url: str, out: Path) -> Path:
    target = out / "video.mp4"
    _run(["yt-dlp", "-f", "mp4/best", "-o", str(target), url])
    return target


def _extract_frames(video: Path, out: Path, max_frames: int) -> list[Path]:
    frames_dir = out / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    _run(["ffmpeg", "-y", "-i", str(video),
          "-vf", f"fps=1/5,{_SCALE}", str(frames_dir / "frame-%02d.jpg")])
    return sorted(frames_dir.glob("frame-*.jpg"))[:max_frames]


def _transcribe(video: Path, out: Path) -> str:
    audio = out / "audio.wav"
    _run(["ffmpeg", "-y", "-i", str(video), "-ar", "16000", "-ac", "1", str(audio)])
    _run(["whisper", str(audio), "--model", "small", "--output_format", "txt",
          "--output_dir", str(out)])
    # whisper names its output after the input audio stem (audio.wav -> audio.txt),
    # not "transcript.txt".
    txt = out / f"{audio.stem}.txt"
    return txt.read_text(encoding="utf-8") if txt.exists() else ""


def fetch_demo_video(url: str, out_dir: Path, max_frames: int = DEFAULT_MAX_FRAMES) -> VideoResult:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        video = _download(url, out_dir)
        frames = _extract_frames(video, out_dir, max_frames)
        transcript = _transcribe(video, out_dir)
        return VideoResult(ok=True, frames=[str(f) for f in frames], transcript=transcript,
                           message="Downloaded and processed demo video.")
    except FileNotFoundError as exc:
        return VideoResult(ok=False, message=f"Tool missing: {exc}")
    except subprocess.CalledProcessError as exc:
        return VideoResult(ok=False, message=f"Video processing failed: {exc}")
    except Exception as exc:  # never let video kill the run
        return VideoResult(ok=False, message=f"Unexpected video error: {exc}")
