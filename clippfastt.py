#!/usr/bin/env python3
"""
ClippFastt — Cloud-friendly 60fps short-form video pre-production CLI.

Analyzes raw gameplay or creator footage using the Gemini API and exports:
  1. Frame-accurate JSON edit sheet (60fps default)
  2. Side-by-side Markdown CapCut cheat sheet
  3. Synced Edge-TTS voiceover (.mp3)
  4. CapCut-ready subtitles (.srt)

No heavy local video rendering required.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

# =============================================================================
# QUICK CONFIG — Edit these defaults or set them in your .env file
# =============================================================================
DEFAULT_MODEL = os.getenv("CLIPPFASTT_MODEL", "gemini-4-hydrogen")
# Tip: For ultra-fast / lowest-cost runs, switch to "gemini-3.5-flash-lite"

DEFAULT_FPS = int(os.getenv("CLIPPFASTT_FPS", "60"))
DEFAULT_VOICE = os.getenv("CLIPPFASTT_VOICE", "en-US-AndrewNeural")
DEFAULT_RATE = os.getenv("CLIPPFASTT_RATE", "+8%")

POPULAR_VOICES = {
    "en-US-AndrewNeural": "Warm, crisp, natural male gamer/storyteller (Default)",
    "en-US-ChristopherNeural": "Deep, punchy male commentary voice",
    "en-US-AriaNeural": "Expressive, energetic female creator voice",
    "en-US-JennyNeural": "Clear, upbeat female narration voice",
    "en-IN-PrabhatNeural": "Clear Indian English male voice",
    "en-IN-NeerjaNeural": "Clear Indian English female voice",
}

STYLE_GUIDES = {
    "gamer": (
        "Write in a natural, fast-paced, first-person gamer storytelling tone. "
        "Sound like a real creator telling a crazy moment to a friend—no robotic "
        "ad copy, no cheesy 'Hey guys welcome back'."
    ),
    "hype": (
        "Write with high energy, punchy short sentences, suspense builds, and "
        "sharp punchlines timed for bass drops and rapid cuts."
    ),
    "tutorial": (
        "Write clear, crisp, zero-fluff step-by-step narration optimized for "
        "fast-paced short-form tech/AI explainers."
    ),
}


# =============================================================================
# STRUCTURED OUTPUT SCHEMA (Ensures valid JSON every single run)
# =============================================================================
class CutSegment(BaseModel):
    clip_number: int = Field(description="Sequential cut number starting at 1")
    start_time: str = Field(description="Start timestamp in MM:SS.ms format (e.g., 00:04.25)")
    end_time: str = Field(description="End timestamp in MM:SS.ms format (e.g., 00:07.80)")
    start_frame: int = Field(description="Exact start frame at target FPS")
    end_frame: int = Field(description="Exact end frame at target FPS")
    action_description: str = Field(description="Key visual event happening on screen")
    voiceover_line: str = Field(description="Exact voiceover line spoken over this cut")
    editing_note: str = Field(
        description="CapCut pacing/FX note (e.g., zoom punch 115%, 1.5x speed ramp, beat drop)"
    )


class EditSheet(BaseModel):
    video_title_idea: str = Field(description="Scroll-stopping Shorts/Reels title idea")
    hook_line: str = Field(description="Opening 2-second hook line to grab attention")
    target_fps: int = Field(description="Target timeline FPS (e.g., 60)")
    total_estimated_duration_sec: float = Field(description="Total edited short duration in seconds")
    full_voiceover_script: str = Field(description="Complete continuous voiceover script")
    segments: List[CutSegment] = Field(description="Ordered list of frame-accurate cuts")


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================
def check_ffprobe() -> bool:
    return shutil.which("ffprobe") is not None


def get_video_duration(video_path: Path) -> float:
    if not check_ffprobe():
        print("Warning: ffprobe (ffmpeg) not found on PATH. Continuing without exact duration metadata.")
        return 0.0

    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        str(video_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    return float(data.get("format", {}).get("duration", 0.0))


def save_markdown_cheatsheet(sheet: EditSheet, md_path: Path) -> None:
    lines = [
        f"# {sheet.video_title_idea}",
        "",
        f"- **Target FPS:** `{sheet.target_fps} fps`",
        f"- **Estimated Short Length:** `{sheet.total_estimated_duration_sec:.1f}s`",
        f"- **Opening Hook:** > {sheet.hook_line}",
        "",
        "## Full Voiceover Script",
        "",
        sheet.full_voiceover_script,
        "",
        "## CapCut Timeline Sheet",
        "",
        "| # | Timecode | Frames | On-Screen Action | Voiceover Line | CapCut Note |",
        "|---|----------|--------|------------------|----------------|-------------|",
    ]
    for seg in sheet.segments:
        timecode = f"`{seg.start_time} - {seg.end_time}`"
        frames = f"`{seg.start_frame} -> {seg.end_frame}`"
        action = seg.action_description.replace("|", "/")
        vo = seg.voiceover_line.replace("|", "/")
        note = seg.editing_note.replace("|", "/")
        lines.append(f"| {seg.clip_number} | {timecode} | {frames} | {action} | {vo} | {note} |")

    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def generate_voiceover(script: str, voice: str, rate: str, mp3_path: Path, srt_path: Path) -> None:
    """Runs edge-tts using the active Python interpreter (works reliably on Windows & Linux)."""
    cmd = [
        sys.executable, "-m", "edge_tts",
        "--voice", voice,
        "--rate", rate,
        "--text", script,
        "--write-media", str(mp3_path),
        "--write-subtitles", str(srt_path),
    ]
    subprocess.run(cmd, check=True)


# =============================================================================
# MAIN CLI ENTRYPOINT
# =============================================================================
def main() -> None:
    load_dotenv()

    # Re-read env overrides after loading .env
    env_model = os.getenv("CLIPPFASTT_MODEL", DEFAULT_MODEL)
    env_fps = int(os.getenv("CLIPPFASTT_FPS", str(DEFAULT_FPS)))
    env_voice = os.getenv("CLIPPFASTT_VOICE", DEFAULT_VOICE)
    env_rate = os.getenv("CLIPPFASTT_RATE", DEFAULT_RATE)

    parser = argparse.ArgumentParser(
        prog="clippfastt",
        description="Generate 60fps JSON/Markdown edit sheets, Edge-TTS voiceovers, and SRT captions.",
    )
    parser.add_argument("video", nargs="?", help="Path to raw input video (e.g., raw_videos/gameplay.mp4)")
    parser.add_argument("--fps", type=int, default=env_fps, help=f"Target timeline FPS (default: {env_fps})")
    parser.add_argument("--model", default=env_model, help=f"Gemini model ID (default: {env_model})")
    parser.add_argument("--style", choices=list(STYLE_GUIDES.keys()), default="gamer", help="Narration style")
    parser.add_argument("--voice", default=env_voice, help=f"Edge-TTS voice (default: {env_voice})")
    parser.add_argument("--rate", default=env_rate, help=f"Edge-TTS speaking rate (default: {env_rate})")
    parser.add_argument("--no-tts", action="store_true", help="Skip voiceover & SRT generation")
    parser.add_argument("--list-voices", action="store_true", help="Show recommended Edge-TTS voices and exit")
    args = parser.parse_args()

    if args.list_voices:
        print("Recommended Edge-TTS Voices:")
        for voice_id, desc in POPULAR_VOICES.items():
            print(f"  - {voice_id:<24} : {desc}")
        return

    if not args.video:
        parser.print_help()
        sys.exit(1)

    video_path = Path(args.video)
    if not video_path.exists():
        sys.exit(f"Error: Video file not found -> {video_path}")

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key or api_key == "paste_your_api_key_here":
        sys.exit(
            "Error: GEMINI_API_KEY is missing.\n"
            "  1. Copy .env.example to .env\n"
            "  2. Paste your Google AI Studio API key next to GEMINI_API_KEY="
        )

    out_dir = Path("output") / video_path.stem
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/4] Inspecting {video_path.name}...")
    duration = get_video_duration(video_path)
    if duration > 0:
        print(f"      Duration: {duration:.2f}s | Target FPS: {args.fps}")
    else:
        print(f"      Target FPS: {args.fps}")

    print("[2/4] Uploading video to Gemini File API...")
    client = genai.Client(api_key=api_key)
    uploaded = client.files.upload(file=str(video_path))

    while uploaded.state.name == "PROCESSING":
        print("      Processing on Google servers, waiting 5s...")
        time.sleep(5)
        uploaded = client.files.get(name=uploaded.name)

    if uploaded.state.name != "ACTIVE":
        sys.exit(f"Error: Video processing failed with state: {uploaded.state.name}")

    print(f"[3/4] Generating {args.fps}fps Edit Sheet with {args.model} ({args.style} style)...")
    duration_hint = f" (total duration: {duration:.2f}s)" if duration > 0 else ""
    prompt = f"""
    You are an expert short-form video editor for YouTube Shorts, Instagram Reels, and TikTok.
    Analyze this raw video{duration_hint} and create a high-retention {args.fps}fps edit sheet.

    Rules:
    - Calculate exact frame numbers using: frame = round(seconds * {args.fps}).
    - {STYLE_GUIDES[args.style]}
    - Start with an immediate 2-second hook that stops the scroll.
    - Keep cuts tight (1.5s to 4s per segment) synced to action peaks and audio beats.
    - Include specific, practical CapCut notes (zoom punches, speed ramps, SFX hits, beat drops).
    - Do NOT invent events that do not happen in the footage.
    """

    try:
        response = client.models.generate_content(
            model=args.model,
            contents=[uploaded, prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=EditSheet,
                temperature=0.4,
            ),
        )
    finally:
        try:
            client.files.delete(name=uploaded.name)
        except Exception:
            pass

    sheet = EditSheet.model_validate_json(response.text)

    json_path = out_dir / f"{video_path.stem}_edit_sheet.json"
    md_path = out_dir / f"{video_path.stem}_edit_sheet.md"
    json_path.write_text(sheet.model_dump_json(indent=2), encoding="utf-8")
    save_markdown_cheatsheet(sheet, md_path)

    print(f"      Saved JSON Sheet  -> {json_path}")
    print(f"      Saved CapCut View -> {md_path}")

    if not args.no_tts:
        print(f"[4/4] Generating voiceover ({args.voice}, {args.rate}) & SRT captions...")
        mp3_path = out_dir / f"{video_path.stem}_voiceover.mp3"
        srt_path = out_dir / f"{video_path.stem}_captions.srt"
        generate_voiceover(sheet.full_voiceover_script, args.voice, args.rate, mp3_path, srt_path)
        print(f"      Saved Voiceover   -> {mp3_path}")
        print(f"      Saved Subtitles   -> {srt_path}")
    else:
        print("[4/4] Skipped TTS (--no-tts enabled).")

    print(f"\nDONE! Open '{out_dir}' and drop your voiceover + captions into CapCut.")


if __name__ == "__main__":
    main()
