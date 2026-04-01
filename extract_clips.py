"""Clip extraction and concatenation module.

Extract highlights from video analysis and create final clips.
"""

import subprocess
import json
from pathlib import Path
from typing import List, Optional


def extract_clip(
    video_path: str,
    start: float,
    end: float,
    output_path: str,
    precise: bool = True
) -> str:
    """Extract a single clip from video.

    Args:
        video_path: Source video path
        start: Start timestamp (seconds)
        end: End timestamp (seconds)
        output_path: Output clip path
        precise: If True, use frame-accurate cutting (slower)
                 If False, use keyframe-aligned cutting (faster, less precise)

    Returns:
        Path to extracted clip
    """
    if precise:
        # Frame-accurate (slower but precise)
        cmd = [
            'ffmpeg', '-i', video_path,
            '-ss', str(start),
            '-to', str(end),
            '-c:v', 'libx264', '-c:a', 'aac',
            '-avoid_negative_ts', 'make_zero',
            output_path
        ]
    else:
        # Fast but approximate
        cmd = [
            'ffmpeg', '-ss', str(start),
            '-i', video_path,
            '-to', str(end - start),
            '-c', 'copy',
            output_path
        ]

    subprocess.run(cmd, capture_output=True)
    return output_path


def batch_extract(
    video_path: str,
    highlights: List[dict],
    output_dir: str,
    precise: bool = True
) -> List[str]:
    """Extract multiple clips from highlights.

    Args:
        video_path: Source video path
        highlights: List of highlight dicts with 'time' and 'end'
        output_dir: Directory for output clips
        precise: Use precise cutting

    Returns:
        List of paths to extracted clips
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    clip_paths = []
    for i, hl in enumerate(highlights, 1):
        clip_name = f"clip_{i:02d}_{hl['time']:.1f}s.mp4"
        clip_path = str(Path(output_dir) / clip_name)

        extract_clip(
            video_path,
            start=hl['time'],
            end=hl['end'],
            output_path=clip_path,
            precise=precise
        )
        clip_paths.append(clip_path)

    return clip_paths


def concatenate_clips(
    clip_paths: List[str],
    output_path: str,
    add_transitions: bool = False,
    transition_duration: float = 0.5
) -> str:
    """Concatenate clips into final video.

    Args:
        clip_paths: List of clip file paths
        output_path: Output video path
        add_transitions: Add fade transitions between clips
        transition_duration: Transition duration in seconds

    Returns:
        Path to final video
    """
    if len(clip_paths) == 0:
        raise ValueError("No clips to concatenate")

    if len(clip_paths) == 1:
        # Just copy single clip
        subprocess.run(['ffmpeg', '-i', clip_paths[0], '-c', 'copy', output_path])
        return output_path

    if not add_transitions:
        # Simple concatenation
        concat_file = output_path.replace('.mp4', '_concat.txt')
        with open(concat_file, 'w') as f:
            for path in clip_paths:
                f.write(f"file '{path}'\n")

        cmd = [
            'ffmpeg', '-f', 'concat', '-safe', '0',
            '-i', concat_file,
            '-c', 'copy',
            output_path
        ]
        subprocess.run(cmd, capture_output=True)
        Path(concat_file).unlink()

    else:
        # Add crossfade transitions (complex)
        # Build filter complex for xfade
        inputs = []
        filter_parts = []

        for i, path in enumerate(clip_paths):
            inputs.extend(['-i', path])

        # Calculate offsets and build xfade chain
        # This is simplified - full implementation needs duration calculation
        filter_complex = ""
        for i in range(len(clip_paths) - 1):
            # Each xfade needs offset = duration of previous clip - transition
            filter_complex += f"[{i}:v][{i+1}:v]xfade=transition=fade:duration={transition_duration}:offset=OFFSET[v{i}];"

        # Final output
        filter_complex += f"[v{len(clip_paths)-2}]"

        cmd = ['ffmpeg'] + inputs + [
            '-filter_complex', filter_complex,
            '-map', f"[v{len(clip_paths)-2}]",
            '-c:v', 'libx264',
            output_path
        ]
        subprocess.run(cmd, capture_output=True)

    return output_path


def create_highlight_video(
    video_path: str,
    analysis_path: str,
    output_path: str,
    target_duration: float = 30.0,
    precise: bool = True
) -> str:
    """Create highlight video from analysis results.

    Args:
        video_path: Source video path
        analysis_path: Path to analysis JSON file
        output_path: Final highlight video path
        target_duration: Target duration in seconds
        precise: Use precise cutting

    Returns:
        Path to created highlight video
    """
    # Load analysis
    with open(analysis_path, 'r') as f:
        analysis = json.load(f)

    # Select highlights for target duration
    highlights = analysis['highlights']
    selected = []
    total_duration = 0

    # Prioritize high-confidence highlights
    sorted_highlights = sorted(
        highlights,
        key=lambda x: 0 if x['confidence'] == 'high' else 1
    )

    for hl in sorted_highlights:
        duration = hl['end'] - hl['time']
        if total_duration + duration <= target_duration:
            selected.append(hl)
            total_duration += duration

        if total_duration >= target_duration * 0.9:  # 90% of target
            break

    # Extract clips
    output_dir = Path(output_path).parent / "temp_clips"
    clip_paths = batch_extract(video_path, selected, str(output_dir), precise)

    # Concatenate
    final = concatenate_clips(clip_paths, output_path, add_transitions=False)

    # Cleanup temp clips
    for path in clip_paths:
        Path(path).unlink(missing_ok=True)
    output_dir.rmdir()

    return final


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Extract and create highlight clips")
    parser.add_argument("video", help="Path to video file")
    parser.add_argument("--analysis", required=True, help="Analysis JSON file")
    parser.add_argument("--output", required=True, help="Output video path")
    parser.add_argument("--duration", type=float, default=30.0, help="Target duration")
    parser.add_argument("--precise", action="store_true", help="Use precise cutting")

    args = parser.parse_args()

    result = create_highlight_video(
        args.video,
        args.analysis,
        args.output,
        target_duration=args.duration,
        precise=args.precise
    )

    print(f"Created highlight video: {result}")