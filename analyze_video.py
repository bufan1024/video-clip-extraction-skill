"""Combined video analysis script.

Provides audio transcription (Whisper) and scene detection (ffmpeg)
for identifying key moments in videos.
"""

import subprocess
import json
import os
from pathlib import Path
from typing import List, Optional

try:
    from faster_whisper import WhisperModel
except ImportError:
    WhisperModel = None

from utils.video_metadata import (
    get_video_metadata,
    get_scene_threshold,
    check_whisper_compatibility
)
from utils.timing_utils import align_transcript_to_scenes


def transcribe_video(video_path: str, model_size: str = "medium") -> dict:
    """Transcribe video using Whisper/faster-whisper.

    Args:
        video_path: Path to video file
        model_size: Whisper model size ('tiny', 'base', 'small', 'medium')

    Returns:
        dict with segments, words, and full transcript
    """
    if WhisperModel is None:
        raise ImportError(
            "faster-whisper not installed. Run: pip install faster-whisper"
        )

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, info = model.transcribe(video_path, word_timestamps=True)

    # Convert to dict format
    transcript_data = {
        'language': info.language,
        'duration': info.duration,
        'segments': []
    }

    for segment in segments:
        seg_dict = {
            'start': segment.start,
            'end': segment.end,
            'text': segment.text,
            'words': []
        }
        if segment.words:
            for word in segment.words:
                seg_dict['words'].append({
                    'start': word.start,
                    'end': word.end,
                    'word': word.word,
                    'probability': word.probability
                })
        transcript_data['segments'].append(seg_dict)

    return transcript_data


def detect_scenes(video_path: str, threshold: float = 0.4) -> List[float]:
    """Detect scene changes using ffmpeg.

    Args:
        video_path: Path to video file
        threshold: Scene detection threshold (0.0-1.0)

    Returns:
        List of timestamps where scene changes detected
    """
    cmd = [
        'ffmpeg', '-i', video_path,
        '-vf', f"select='gt(scene\\,{threshold})',showinfo",
        '-f', 'null', '-'
    ]

    result = subprocess.run(cmd, capture_output=True, text=True, stderr=subprocess.STDOUT)

    # Parse timestamps from showinfo output
    scene_times = []
    for line in result.stdout.split('\n'):
        if 'pts_time:' in line:
            try:
                time_str = line.split('pts_time:')[1].split()[0]
                scene_times.append(float(time_str))
            except (IndexError, ValueError):
                continue

    return scene_times


def analyze_video(
    video_path: str,
    video_type: str = "vlog",
    model_size: str = "medium",
    output_dir: Optional[str] = None
) -> dict:
    """Run full video analysis pipeline.

    Args:
        video_path: Path to video file
        video_type: Type of video ('tiktok', 'vlog', 'tutorial', 'interview')
        model_size: Whisper model size
        output_dir: Directory to save analysis results

    Returns:
        dict with metadata, transcript, scenes, and highlights
    """
    # Phase 1: Get metadata
    metadata = get_video_metadata(video_path)

    # Phase 2: Run analysis in parallel (conceptually)
    threshold = get_scene_threshold(video_type)

    # Check Whisper compatibility
    if not check_whisper_compatibility(metadata['audio_codec']):
        # Convert audio first
        audio_path = video_path.replace('.mp4', '_audio.wav')
        subprocess.run([
            'ffmpeg', '-i', video_path,
            '-vn', '-acodec', 'pcm_s16le',
            audio_path
        ], capture_output=True)
        transcript = transcribe_video(audio_path, model_size)
        os.remove(audio_path)
    else:
        transcript = transcribe_video(video_path, model_size)

    scenes = detect_scenes(video_path, threshold)

    # Phase 3: Synthesis
    highlights = align_transcript_to_scenes(
        transcript['segments'],
        scenes,
        tolerance=2.0
    )

    result = {
        'metadata': metadata,
        'transcript': transcript,
        'scenes': scenes,
        'highlights': highlights
    }

    # Save to file if output_dir specified
    if output_dir:
        output_path = Path(output_dir) / f"{Path(video_path).stem}_analysis.json"
        with open(output_path, 'w') as f:
            json.dump(result, f, indent=2)

    return result


def print_analysis_summary(analysis: dict) -> None:
    """Print human-readable analysis summary.

    Args:
        analysis: Analysis result dict
    """
    print("=" * 50)
    print("VIDEO ANALYSIS SUMMARY")
    print("=" * 50)

    meta = analysis['metadata']
    print(f"\nVideo: {meta['title']}")
    print(f"Duration: {meta['duration']:.1f}s")
    print(f"Resolution: {meta['resolution']}")

    print(f"\nTranscribed {len(analysis['transcript']['segments'])} segments")
    print(f"Detected {len(analysis['scenes'])} scene changes")

    print("\n--- HIGHLIGHTS ---")
    for i, hl in enumerate(analysis['highlights'], 1):
        print(f"\n{i}. [{hl['time']:.1f}s - {hl['end']:.1f}s] ({hl['confidence']})")
        print(f"   Type: {hl['type']}")
        print(f"   Content: {hl['text'][:80]}...")

    print("=" * 50)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Analyze video for key moments")
    parser.add_argument("video", help="Path to video file")
    parser.add_argument("--type", default="vlog", choices=['tiktok', 'vlog', 'tutorial', 'interview'])
    parser.add_argument("--model", default="medium", help="Whisper model size")
    parser.add_argument("--output", help="Output directory for analysis JSON")

    args = parser.parse_args()

    analysis = analyze_video(
        args.video,
        video_type=args.type,
        model_size=args.model,
        output_dir=args.output
    )

    print_analysis_summary(analysis)