"""Video clip extraction utilities."""

from .video_metadata import (
    get_video_metadata,
    get_processing_strategy,
    get_scene_threshold,
    check_whisper_compatibility
)

from .timing_utils import (
    seconds_to_timestamp,
    timestamp_to_seconds,
    find_word_boundary,
    align_transcript_to_scenes,
    deduplicate_highlights
)