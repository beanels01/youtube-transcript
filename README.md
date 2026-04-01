# 🎙️ youtube-transcript

OpenClaw skill for turning YouTube videos into polished, speaker-labeled transcripts — published directly to Notion.

> Download → Transcribe → Identify speakers → Fix errors → Summarize → Publish

## Features

- **Playlist support** — feed a playlist URL, process all videos automatically
- **Speaker diarization** — AI identifies who's speaking (via Replicate whisper-diarization)
- **LLM proofreading** — parallel batch processing fixes transcription errors, adds punctuation, bolds proper nouns
- **Neutral summaries** — auto-generated per-video summaries with balanced perspective (both sides presented)
- **Notion publishing** — color-coded speaker labels, verdict/info tables, structured index page
- **CJK optimized** — proper noun correction maps for Chinese names and legal terminology
- **Resumable** — saves progress per batch; survives interruptions

## Pipeline

```
YouTube URL / Playlist
  ↓ yt-dlp + ffmpeg
Audio (MP3, mono 16kHz)
  ↓ Replicate (whisper-diarization)
Raw transcript + speaker labels
  ↓ Regex correction map
Fixed proper nouns
  ↓ LLM polish (15-20 parallel workers)
Proofread transcript with **bold names** and punctuation
  ↓ LLM summary (neutral, both-sides)
Per-session summaries
  ↓ Notion API
Published pages with color-coded speakers
```

## Cost

| 10 hours of video | Cost |
|---|---|
| Replicate (transcription + diarization) | ~$3 |
| LLM polish (Qwen 3.6 free / Sonnet ~$1) | $0–1 |
| Notion API | Free |
| **Total** | **~$3–4** |

## Requirements

- `yt-dlp` — YouTube download
- `ffmpeg` — audio conversion
- [Replicate](https://replicate.com) API token
- [OpenRouter](https://openrouter.ai) API key (or any LLM provider)
- [Notion](https://www.notion.so/profile/integrations) integration token

## Quick start

```bash
openclaw skills install youtube-transcript
```

Set environment variables:
```bash
export REPLICATE_API_TOKEN="r8_..."
export OPENROUTER_API_KEY="sk-or-..."
export NOTION_API_KEY="ntn_..."
```

Then ask your agent:
```
Transcribe this YouTube playlist and publish to Notion: https://youtube.com/playlist?list=...
```

## Speaker colors (Notion)

| Role | Color |
|------|-------|
| 審判長 / Judge | 🔵 Blue |
| 檢察官 / Prosecutor | 🔴 Red |
| 辯護人 / Defense | 🟢 Green |
| 被告 / Defendant | 🟣 Purple |

Colors are customizable in the script.

## Scripts

| File | Purpose |
|------|---------|
| `scripts/replicate_pipeline.sh` | Download audio + submit to Replicate |
| `scripts/fix_names.py` | Proper noun regex correction |
| `scripts/polish_parallel.py` | Parallel LLM proofreading + Notion upload |
| `scripts/add_summaries_to_index.py` | Generate neutral summaries |
| `scripts/speaker_mapping_example.json` | Speaker ID → name mapping example |

## License

MIT
