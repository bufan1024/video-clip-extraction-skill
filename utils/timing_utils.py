"""Timestamp conversion and alignment utilities."""

from typing import List, Tuple, Optional


def seconds_to_timestamp(seconds: float) -> str:
    """Convert seconds to HH:MM:SS.mmm format.

    Args:
        seconds: Time in seconds

    Returns:
        Timestamp string (e.g., '00:01:23.500')
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:03.3f}"


def timestamp_to_seconds(timestamp: str) -> float:
    """Convert timestamp string to seconds.

    Args:
        timestamp: Timestamp in HH:MM:SS or HH:MM:SS.mmm format

    Returns:
        Time in seconds
    """
    parts = timestamp.split(':')
    if len(parts) == 3:
        hours, minutes, seconds = parts
        return float(hours) * 3600 + float(minutes) * 60 + float(seconds)
    elif len(parts) == 2:
        minutes, seconds = parts
        return float(minutes) * 60 + float(seconds)
    else:
        return float(timestamp)


def find_word_boundary(
    transcript: List[dict],
    target_time: float,
    tolerance: float = 1.0
) -> Optional[Tuple[float, float]]:
    """Find word boundary timestamps nearest to target time.

    Args:
        transcript: List of transcript segments with word_timestamps
        target_time: Target timestamp in seconds
        tolerance: Maximum distance from target (seconds)

    Returns:
        Tuple of (start, end) timestamps for clean cut, or None
    """
    best_boundary = None
    best_distance = tolerance

    for segment in transcript:
        if 'words' not in segment:
            continue

        for word in segment['words']:
            word_start = word.get('start', 0)
            word_end = word.get('end', 0)

            # Check if word is near target
            dist_to_start = abs(word_start - target_time)
            dist_to_end = abs(word_end - target_time)

            if dist_to_start < best_distance:
                best_distance = dist_to_start
                best_boundary = (word_start, word_end)

            if dist_to_end < best_distance and dist_to_end < best_distance:
                best_distance = dist_to_end
                best_boundary = (word_end, None)  # End boundary only

    return best_boundary


def align_transcript_to_scenes(
    transcript_segments: List[dict],
    scene_times: List[float],
    tolerance: float = 2.0
) -> List[dict]:
    """Align transcript segments with scene changes.

    Args:
        transcript_segments: Whisper transcript segments
        scene_times: Detected scene change timestamps
        tolerance: Maximum time difference for alignment

    Returns:
        List of aligned highlights with type and confidence
    """
    highlights = []

    # Keywords indicating important content
    keywords = [
        'important', 'key', 'tip', 'remember', 'secret', 'hack',
        'first', 'last', 'best', 'worst', 'most', 'critical',
        'step', 'finally', 'conclusion', 'summary', 'main'
    ]

    # Rule 1: Speech at scene change = key moment (HIGH confidence)
    for scene_time in scene_times:
        for segment in transcript_segments:
            seg_start = segment.get('start', 0)
            seg_end = segment.get('end', 0)

            # Check if segment overlaps with scene time
            if abs(seg_start - scene_time) <= tolerance or abs(seg_end - scene_time) <= tolerance:
                text = segment.get('text', '').lower()

                # Check for keywords
                has_keyword = any(kw in text for kw in keywords)

                highlights.append({
                    'time': scene_time,
                    'end': seg_end,
                    'type': 'speech_scene',
                    'confidence': 'high' if has_keyword else 'medium',
                    'text': segment.get('text', '')
                })
                break

    # Rule 2: Extended speech with keywords = important explanation
    for segment in transcript_segments:
        duration = segment.get('end', 0) - segment.get('start', 0)
        text = segment.get('text', '').lower()

        if duration > 10:  # Extended speech
            has_keyword = any(kw in text for kw in keywords)
            if has_keyword:
                highlights.append({
                    'time': segment.get('start', 0),
                    'end': segment.get('end', 0),
                    'type': 'extended_speech',
                    'confidence': 'medium',
                    'text': segment.get('text', '')
                })

    return deduplicate_highlights(highlights)


def deduplicate_highlights(highlights: List[dict]) -> List[dict]:
    """Remove overlapping/duplicate highlights.

    Args:
        highlights: List of highlight dicts

    Returns:
        Deduplicated list sorted by time
    """
    if not highlights:
        return []

    # Sort by time
    sorted_highlights = sorted(highlights, key=lambda x: x['time'])

    # Remove overlapping (keep higher confidence)
    deduped = []
    for hl in sorted_highlights:
        # Check if overlaps with existing
        overlaps = False
        for existing in deduped:
            if abs(hl['time'] - existing['time']) < 5:  # 5 second window
                overlaps = True
                # Keep higher confidence
                if hl['confidence'] == 'high' and existing['confidence'] != 'high':
                    deduped.remove(existing)
                    deduped.append(hl)
                break

        if not overlaps:
            deduped.append(hl)

    return sorted(deduped, key=lambda x: x['time'])