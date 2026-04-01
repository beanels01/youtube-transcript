---
name: youtube-transcript
description: Transcribe YouTube videos with AI speaker diarization, LLM-powered proofreading, and auto-publish to Notion. Supports playlists, parallel processing, and CJK languages.
metadata: {"openclaw":{"requires":{"bins":["yt-dlp","ffmpeg"],"env":["REPLICATE_API_TOKEN"]},"primaryEnv":"REPLICATE_API_TOKEN","emoji":"🎙️"}}
---

# YouTube Transcript Skill

Convert YouTube hearing/court videos into polished, speaker-labeled transcripts on Notion.

## Pipeline

```
YouTube playlist URL
  ↓
1. yt-dlp: download audio (WAV → MP3)
  ↓
2. Replicate (whisper-diarization): transcribe + speaker separation
  ↓
3. Name mapping: SPEAKER_00 → 審判長, SPEAKER_01 → 檢察官, etc.
  ↓
4. Proper noun fix: regex replace Whisper misrecognitions
  ↓
5. LLM polish (parallel): fix typos, add punctuation, bold names
  ↓
6. LLM summary (neutral, both-sides): per-session summaries
  ↓
7. Notion upload: color-coded speakers, verdict table, summaries
```

## Required Tools

- `yt-dlp` — YouTube audio download
- `ffmpeg` — audio conversion (WAV → mono 16kHz MP3)
- Replicate API — `thomasmol/whisper-diarization` model for transcription + speaker diarization
- OpenRouter API (or any LLM API) — for polishing and summarization
- Notion API — for publishing

## Environment Variables

| Variable | Required | Description |
|----------|:--------:|-------------|
| `REPLICATE_API_TOKEN` | ✅ | Replicate API key for whisper-diarization |
| `OPENROUTER_API_KEY` | Optional | For LLM polishing (can use any provider) |
| `NOTION_API_KEY` | Optional | For Notion publishing |

## Usage

### Step 1: Get video list from playlist

```bash
yt-dlp --flat-playlist --print "%(id)s %(title)s %(duration_string)s" "PLAYLIST_URL"
```

### Step 2: Download + transcribe with Replicate

For each video:

```bash
# Download audio
yt-dlp -x --audio-format wav -o "/tmp/VIDEO_ID.%(ext)s" "https://www.youtube.com/watch?v=VIDEO_ID"

# Convert to MP3 (smaller upload)
ffmpeg -i /tmp/VIDEO_ID.wav -ac 1 -ar 16000 -b:a 64k /tmp/VIDEO_ID.mp3 -y

# Upload to Replicate
curl -X POST "https://api.replicate.com/v1/files" \
  -H "Authorization: Bearer $REPLICATE_API_TOKEN" \
  -F "content=@/tmp/VIDEO_ID.mp3"

# Run whisper-diarization
curl -X POST "https://api.replicate.com/v1/predictions" \
  -H "Authorization: Bearer $REPLICATE_API_TOKEN" \
  -d '{"version":"LATEST_VERSION","input":{"file":"FILE_URL","language":"zh"}}'
```

### Step 3: Speaker name mapping

Create `speaker_mapping.json`:
```json
{
  "VIDEO_ID": {
    "SPEAKER_00": "審判長",
    "SPEAKER_01": "檢察官",
    "SPEAKER_02": "辯護人—柯文哲"
  }
}
```

Identify speakers by analyzing first 3 segments per speaker — look for role indicators like "審判長", "檢察官論告", "辯護人", "被告" in content.

### Step 4: Proper noun correction

Build a regex replacement map for Whisper misrecognitions:
```python
REPLACEMENTS = {
    "進化城": "京華城",  # common Whisper errors
    "假官": "檢察官",
    "何一婷": "合議庭",
    "軍院": "鈞院",
    # ... add domain-specific corrections
}
```

### Step 5: LLM polishing (parallel)

Use system prompt:
```
你是法律逐字稿校對專家。
1. 修正錯字
2. 加標點符號
3. 人名用 **粗體**
4. 法律術語用正確寫法
5. 不改變原意、不刪段
6. 保留 [H:MM:SS] 說話者：格式
```

Batch 25 segments per call, run 15-20 parallel workers for speed.

### Step 6: Neutral summary generation

System prompt for summaries:
```
必須嚴格中立，兩造並陳，不做事實認定，不下結論。
檢方說法用「檢方主張」「檢方認為」
辯方說法用「辯方主張」「辯方認為」
爭議事實用「雙方就...有不同認定」
不使用「不法利益」等結論性詞語
```

### Step 7: Notion upload

Use Notion API to create pages with:
- Speaker labels with role-based colors (審判長=blue, 檢察官=red, 辯護人=green, 被告=purple)
- Parse `**bold**` from LLM output into Notion `annotations.bold`
- Index page with verdict table + per-session summaries

## Cost Estimates (42 hours of audio)

| Component | Cost |
|-----------|------|
| Replicate whisper-diarization | ~$10 |
| LLM polishing (Qwen 3.6 free) | $0 |
| LLM polishing (Sonnet) | ~$4 |
| Notion API | Free |
| **Total** | **$10-14** |

## Performance (42 hours, 16 videos)

| Step | Time |
|------|------|
| Download (16 videos) | ~10 min |
| Replicate transcription | ~90 min |
| LLM polish (20 parallel) | ~30 min |
| Notion upload | ~15 min |
| **Total** | **~2.5 hours** |

## Scripts

See `{baseDir}/scripts/` for reference implementations:
- `replicate_pipeline.sh` — download + transcribe
- `polish_parallel.py` — parallel LLM polishing + Notion upload
- `fix_names.py` — proper noun correction
- `add_summaries_to_index.py` — neutral summary generation

## Tips

- Whisper consistently confuses similar-sounding Chinese names — always build a correction map
- Speaker diarization accuracy drops with 10+ speakers; verify manually for large hearings
- Free LLM models (Qwen 3.6) produce comparable quality to paid models for Chinese text correction
- Notion API only supports append, not prepend — plan page structure accordingly
- Use `nohup` for long-running pipelines to survive session disconnects
