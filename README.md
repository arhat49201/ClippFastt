# ClippFastt

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)

**ClippFastt** is a lightweight, cloud-friendly pre-production CLI built for short-form gaming and creator videos (YouTube Shorts, Instagram Reels, and TikTok).

Instead of slowing down a modest laptop with heavy local rendering, ClippFastt offloads video indexing and storytelling script generation to the Gemini API and pairs it with `ffprobe` + `edge-tts` to output everything you need before opening CapCut:

- **Frame-Accurate 60fps JSON Edit Sheet** (`_edit_sheet.json`) — Pydantic-validated timestamps, exact frame numbers, and pacing notes.
- **Readable CapCut Cheat Sheet** (`_edit_sheet.md`) — Side-by-side timeline table with zoom punches, speed ramps, and beat drops.
- **Natural First-Person Voiceover** (`_voiceover.mp3`) — Generated via `edge-tts` with customizable voices and speed.
- **Synced Captions** (`_captions.srt`) — Drag-and-drop subtitles ready for CapCut.

---

## Project Structure

```text
ClippFastt/
├── .devcontainer/
│   └── devcontainer.json      # Auto-installs ffmpeg & Python packages in GitHub Codespaces
├── colab/
│   └── ClippFastt_Colab.ipynb # Ready-to-run Google Colab notebook
├── examples/
│   ├── sample_edit_sheet.json # Sample JSON output
│   └── sample_edit_sheet.md   # Sample CapCut table output
├── raw_videos/                # Drop your raw clips here (ignored by Git)
├── output/                    # Generated sheets, audio & captions (ignored by Git)
├── .env.example               # Template for your GEMINI_API_KEY
├── .gitignore                 # Protects secrets and heavy media files
├── clippfastt.py              # Main CLI script
├── requirements.txt           # Python dependencies
└── LICENSE                    # MIT License
```

---

## Quickstart

### 1. Clone & Install
```bash
git clone https://github.com/arhat49201/ClippFastt.git
cd ClippFastt
pip install -r requirements.txt
```
*(Make sure `ffmpeg` / `ffprobe` is installed on your machine, or launch this repo in **GitHub Codespaces** where `.devcontainer` installs everything automatically.)*

### 2. Add Your API Key
Copy `.env.example` to `.env` and paste your Google AI Studio key:
```bash
cp .env.example .env
```
Edit `.env`:
```env
GEMINI_API_KEY=your_real_key_here
```

### 3. Run on Any Raw Video
Drop a raw clip into `raw_videos/` and run:
```bash
python clippfastt.py raw_videos/gameplay.mp4
```

Your Editing-ready assets will appear inside `output/gameplay/`.

---

## CLI Options

| Flag | Default | Description |
|------|---------|-------------|
| `--fps` | `60` | Target timeline FPS for frame math (`30`, `60`, etc.) |
| `--model` | `gemini-4-hydrogen` | Gemini model ID (`gemini-4-hydrogen` or `gemini-3.5-flash-lite`) |
| `--style` | `gamer` | Voiceover style: `gamer`, `hype`, or `tutorial` |
| `--voice` | `en-US-AndrewNeural` | Edge-TTS voice ID (run `--list-voices` to view picks) |
| `--rate` | `+8%` | Voiceover speed adjustment (e.g., `+5%`, `+12%`) |
| `--no-tts` | `False` | Export only the JSON + Markdown edit sheets |
| `--list-voices` | — | Print recommended creator voices and exit |

Example with custom options:
```bash
python clippfastt.py raw_videos/clutch.mp4 --fps 60 --style hype --voice en-US-ChristopherNeural --rate +10%
```

---

## Example Output
Check out [`examples/sample_edit_sheet.md`](examples/sample_edit_sheet.md) and [`examples/sample_edit_sheet.json`](examples/sample_edit_sheet.json) to see what ClippFastt generates.

## License
Released under the [MIT License](LICENSE).
