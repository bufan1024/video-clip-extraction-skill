"""Video metadata extraction utilities."""

import subprocess
import json
from pathlib import Path
from typing import Optional


def get_video_metadata(video_path: str) -> dict:
    """Extract video metadata using ffprobe.

    Args:
        video_path: Path to video file

    Returns:
        dict with: duration, resolution, fps, audio_codec, video_codec
    """
    cmd = [
        'ffprobe', '-v', 'quiet',
        '-print_format', 'json',
        '-show_format', '-show_streams',
        video_path
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    data = json.loads(result.stdout)

    # Find video and audio streams
    video_stream = None
    audio_stream = None
    for stream in data.get('streams', []):
        if stream['codec_type'] == 'video':
            video_stream = stream
        elif stream['codec_type'] == 'audio':
            audio_stream = stream

    return {
        'duration': float(data['format'].get('duration', 0)),
        'resolution': f"{video_stream.get('width', 0)}x{video_stream.get('height', 0)}" if video_stream else 'N/A',
        'fps': eval(video_stream.get('r_frame_rate', '0/1')) if video_stream else 0,
        'audio_codec': audio_stream.get('codec_name', 'N/A') if audio_stream else 'N/A',
        'video_codec': video_stream.get('codec_name', 'N/A') if video_stream else 'N/A',
        'title': data['format'].get('tags', {}).get('title', Path(video_path).stem)
    }


def get_processing_strategy(duration: float) -> str:
    """Determine processing strategy based on video duration.

    Args:
        duration: Video duration in seconds

    Returns:
        Strategy string: 'full', 'sampling', 'chunked', 'targeted'
    """
    if duration < 60:
        return 'full'
    elif duration < 300:  # 5 minutes
        return 'sampling'
    elif duration < 600:  # 10 minutes
        return 'chunked'
    else:
        return 'targeted'


def get_scene_threshold(video_type: str) -> float:
    """Get recommended scene detection threshold by video type.

    Args:
        video_type: 'tiktok', 'vlog', 'tutorial', 'interview'

    Returns:
        Threshold value for ffmpeg scene detection
    """
    thresholds = {
        'tiktok': 0.3,      # Fast cuts, many transitions
        'vlog': 0.5,        # Fewer, meaningful changes
        'tutorial': 0.4,    # Step transitions
        'interview': 0.4,   # Speaker changes
    }
    return thresholds.get(video_type, 0.4)


def check_whisper_compatibility(audio_codec: str) -> bool:
    """Check if audio codec is compatible with Whisper.

    Args:
        audio_codec: Audio codec name (e.g., 'aac', 'mp3', 'opus')

    Returns:
        True if compatible, False if conversion needed
    """
    compatible = ['aac', 'mp3', 'wav', 'flac', 'ogg', 'opus']
    return audio_codec.lower() in compatible