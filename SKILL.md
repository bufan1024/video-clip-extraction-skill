---
name: video-clip-extraction
description: Use when processing social media/short videos to extract key points, highlight moments, speech content, and create edited clips. Triggers when user wants to analyze video content, create summaries, extract specific scenes, produce shortened clips, or mentions video highlights/key moments.
---

# Video Clip Extraction

## Overview

Extract meaningful content from short videos using hybrid AI + traditional tools.

**Core principle:** Multi-layer analysis (audio transcription + visual scene detection + content synthesis) produces accurate highlight identification. Single-method approaches miss critical moments.

## When to Use

Use for:
- Social media videos (TikTok, Instagram Reels, YouTube Shorts)
- Vlogs and personal content
- Interview/explanation videos
- Any video needing content extraction or summarization

**Don't use for:**
- Live streaming (different pipeline)
- Full video transcoding (use ffmpeg directly)
- Single-frame extraction only

## Workflow

```
Video Input → Analysis (Parallel) → Synthesis → Output
     │              │                  │           │
     ▼              ▼                  ▼           ▼
  Download      Whisper           Combine        ffmpeg
  or load      + Scene Det       timestamps     clips
               + OCR (opt)       with scenes    + concat
```

### Phase 1: Video Acquisition

```bash
# Download from URL
yt-dlp -f "best[height<=1080]" URL

# Get metadata FIRST (determines strategy)
ffprobe -v quiet -print_format json -show_format video.mp4
```

**Key metadata:** Duration (strategy), resolution (thresholds), audio codec (Whisper compatibility)

### Phase 2: Analysis (Run in Parallel)

#### A: Transcription with Word Timestamps (REQUIRED)

**Tool:** Whisper/faster-whisper (recommended) OR any service providing word-level timestamps.

```bash
# Whisper transcription
whisper video.mp4 --model medium --output_format json

# OR faster-whisper (recommended - 4x faster)
from faster_whisper import WhisperModel
model = WhisperModel("medium")
segments, info = model.transcribe("video.mp4", word_timestamps=True)
```

**Output:** Transcript with word-level timestamps for clean cuts.

**Acceptable alternatives:** AssemblyAI, Deepgram, Google Speech-to-Text — ONLY if they provide word-level timestamps in accessible format. YouTube auto-captions are NOT acceptable (no word timestamps, poor accuracy).

#### B: Scene Detection

```bash
# Scene changes with adjustable threshold
ffmpeg -i video.mp4 -vf "select='gt(scene\,THRESHOLD)'" -vsync 0 keyframes/%03d.jpg
```

| Video Type | Threshold | Reason |
|------------|-----------|--------|
| TikTok/fast-cut | 0.3-0.4 | Many quick transitions |
| Vlog/steady | 0.5-0.6 | Fewer, meaningful changes |
| Tutorial | 0.4-0.5 | Step transitions important |

#### C: Text Detection (Optional)

```python
# For videos with captions/text overlays
import cv2
# Sample frames at 1fps, detect high-contrast regions in bottom third
```

### Phase 3: Synthesis

**Combine transcript + scenes to identify highlights:**

```python
def find_highlights(transcript, scenes):
    highlights = []

    # Rule 1: Speech at scene change = key moment (HIGH confidence)
    for scene_time in scenes:
        speech = find_transcript_near(transcript, scene_time, tolerance=2.0)
        if speech and has_keywords(speech.text):
            highlights.append({'time': scene_time, 'type': 'speech_scene', 'confidence': 'high'})

    # Rule 2: Extended speech with keywords = important explanation
    for segment in transcript:
        if segment.duration > 10 and has_keywords(segment.text):
            highlights.append({'time': segment.start, 'type': 'extended_speech', 'confidence': 'medium'})

    return deduplicate(highlights)
```

**Keyword indicators:** important, key, tip, remember, secret, step 1, finally, conclusion, best, worst, most, critical

### Phase 4: Clip Generation

```bash
# Single clip - use word-boundary timestamps from Whisper
ffmpeg -i video.mp4 -ss START -to END clip.mp4

# Concatenate clips
ffmpeg -f concat -safe 0 -i clips.txt -c copy final.mp4

# Add transitions (optional)
ffmpeg -i clip1.mp4 -i clip2.mp4 -filter_complex \
    "[0:v][1:v]xfade=transition=fade:duration=0.5:offset=OFFSET[v]" -map "[v]" merged.mp4
```

## Quick Reference

| Task | Command |
|------|---------|
| Get metadata | `ffprobe -v quiet -show_format video.mp4` |
| Transcribe | `whisper video.mp4 --model medium --output_format json` |
| Detect scenes | `ffmpeg -i video.mp4 -vf "select='gt(scene\,0.4)'" -vsync 0 kf/%03d.jpg` |
| Extract clip | `ffmpeg -i video.mp4 -ss START -to END clip.mp4` |
| Concatenate | `ffmpeg -f concat -i list.txt -c copy output.mp4` |

## Processing Strategy by Duration

| Duration | Strategy |
|----------|----------|
| < 1 min | Full analysis |
| 1-5 min | Scene + speech sampling |
| 5-10 min | Chunked processing |
| > 10 min | Targeted extraction only |

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| **Skipping transcription** | Waveform ≠ content. Whisper reveals meaning + word boundaries. |
| **Single threshold for all** | TikTok: 0.3-0.4, Vlog: 0.5-0.6, Tutorial: 0.4-0.5 |
| **Arbitrary timestamps** | Use Whisper word timestamps for clean cuts. |
| **Scene-only analysis** | Key moment = scene change + significant speech. |
| **-c copy with precise cuts** | Use `-ss` after `-i` for frame-accurate (slower but precise). |
| **Mismatched codecs concat** | Extract all clips with same settings before concat. |

## Red Flags - STOP

- "I'll just use scene detection" → Missing speech content
- "Audio waveform is enough" → Waveform ≠ words
- "YouTube auto-captions work" → No word timestamps, poor accuracy
- "Manual review is fine" → Automate with synthesis
- "One threshold works" → Video type matters
- "Random timestamps" → Use word boundaries from transcript

**All of these lead to disjointed clips. Use the full pipeline with proper transcription.**

## Dependencies

```bash
brew install ffmpeg              # macOS
pip install faster-whisper       # Transcription
pip install yt-dlp               # Downloads (optional)
pip install opencv-python        # Text detection (optional)
```