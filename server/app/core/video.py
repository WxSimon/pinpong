"""
Video processing utilities using FFmpeg.
视频剪辑、合并、转换
"""

import asyncio
import subprocess
import os
import logging
import shutil
from typing import List, Optional
from pathlib import Path

logger = logging.getLogger(__name__)

from app.core.config import UPLOAD_DIR, OUTPUT_DIR


def ensure_directories():
    """Ensure upload and output directories exist."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def get_video_duration(video_path: str) -> Optional[float]:
    """Get video duration using ffprobe."""
    try:
        cmd = [
            'ffprobe',
            '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1',
            video_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        duration_str = result.stdout.strip()
        return float(duration_str)
    except Exception as e:
        logger.error(f"Error getting video duration: {e}")
        return None


async def extract_segment(
    video_path: str,
    start_time: float,
    end_time: float,
    output_path: str
) -> bool:
    """
    Extract a segment from video.
    """
    try:
        duration = end_time - start_time
        cmd = [
            'ffmpeg',
            '-y',
            '-ss', str(start_time),
            '-i', video_path,
            '-t', str(duration),
            '-c', 'copy',
            output_path
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await process.wait()

        if process.returncode == 0:
            logger.info(f"Extracted segment: {output_path}")
            return True
        else:
            logger.error(f"FFmpeg error extracting segment")
            return False
    except Exception as e:
        logger.error(f"Error extracting segment: {e}")
        return False


async def merge_segments(
    segment_paths: List[str],
    output_path: str
) -> bool:
    """
    Merge multiple video segments into one video.
    """
    if not segment_paths:
        logger.error("No segments to merge")
        return False

    try:
        # Create a temporary file listing the segments
        list_file = OUTPUT_DIR / "segments_list.txt"
        with open(list_file, 'w') as f:
            for path in segment_paths:
                f.write(f"file '{path}'\n")

        cmd = [
            'ffmpeg',
            '-y',
            '-f', 'concat',
            '-safe', '0',
            '-i', str(list_file),
            '-c', 'copy',
            output_path
        ]

        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        await process.wait()

        # Clean up temporary file
        if list_file.exists():
            os.remove(list_file)

        if process.returncode == 0:
            logger.info(f"Merged segments to: {output_path}")
            return True
        else:
            logger.error(f"FFmpeg merge error")
            return False
    except Exception as e:
        logger.error(f"Error merging segments: {e}")
        return False


async def process_clip(
    video_path: str,
    segments: List[dict],
    output_filename: str
) -> Optional[str]:
    """
    Process a video clip based on selected segments.
    """
    ensure_directories()

    # Create temporary directory for segments
    temp_dir = OUTPUT_DIR / f"temp_{output_filename}"
    temp_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Extract each segment
        segment_paths = []
        for i, seg in enumerate(segments):
            segment_path = str(temp_dir / f"segment_{i}.mp4")
            success = await extract_segment(
                video_path,
                seg['start'],
                seg['end'],
                segment_path
            )
            if success:
                segment_paths.append(segment_path)

        if not segment_paths:
            logger.error("No segments were successfully extracted")
            return None

        # Merge segments
        output_path = OUTPUT_DIR / f"{output_filename}.mp4"

        # If only one segment, just copy it
        if len(segment_paths) == 1:
            shutil.copy(segment_paths[0], output_path)
            logger.info(f"Created single segment clip: {output_path}")
            return str(output_path)

        success = await merge_segments(segment_paths, str(output_path))

        if success:
            logger.info(f"Created clip: {output_path}")
            return str(output_path)
        else:
            logger.error("Failed to merge segments")
            return None

    except Exception as e:
        logger.error(f"Error processing clip: {e}")
        return None

    finally:
        # Clean up temporary directory
        if temp_dir.exists():
            shutil.rmtree(temp_dir)
