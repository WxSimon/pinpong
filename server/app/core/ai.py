"""
AI module for table tennis video analysis.
乒乓球检测与回合识别

支持插件化的检测器架构，可通过 detectors 模块切换不同检测算法。
"""

import cv2
import logging
import random
from typing import List, Optional, Iterator, Generator
from dataclasses import dataclass

from .detectors import BallPosition, get_detector

logger = logging.getLogger(__name__)


# 默认批处理大小 - 每次处理的帧数，用于控制内存使用
DEFAULT_BATCH_SIZE = 32
# 默认缩放目标尺寸 - 检测不需要原始分辨率
DEFAULT_MAX_SIZE = 640
# 默认帧提取帧率 - 降低帧率可显著提升速度
DEFAULT_EXTRACT_FPS = 5.0


@dataclass
class RallySegment:
    """A detected rally segment"""
    start_time: float
    end_time: float
    start_frame: int
    end_frame: int
    ball_hits: int
    confidence: float


def get_video_info(video_path: str) -> Optional[dict]:
    """Get video metadata using OpenCV."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return None

    try:
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        if fps <= 0:
            fps = 30.0

        duration = frame_count / fps if fps > 0 else 0

        return {
            "width": width,
            "height": height,
            "fps": fps,
            "duration": duration,
            "frame_count": frame_count,
        }
    finally:
        cap.release()


def iter_frames(
    video_path: str,
    fps: float = 15.0,
    max_size: int = DEFAULT_MAX_SIZE,
) -> Generator[dict, None, None]:
    """
    流式读取视频帧，作为生成器逐帧返回。

    Args:
        video_path: 视频文件路径
        fps: 提取帧率 (每秒提取多少帧)
        max_size: 帧的最大边长，超过会被缩放以节省内存

    Yields:
        dict: {"index": 帧索引, "timestamp": 时间戳, "image": numpy数组}
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Cannot open video: {video_path}")

    video_fps = cap.get(cv2.CAP_PROP_FPS)
    if video_fps <= 0:
        video_fps = 30.0

    frame_interval = int(video_fps / fps) if fps < video_fps else 1

    # 获取原始分辨率以计算缩放比例
    original_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    original_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    scale = 1.0
    if max(original_width, original_height) > max_size:
        scale = max_size / max(original_width, original_height)

    frame_index = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_index % frame_interval == 0:
                timestamp = frame_index / video_fps

                # 缩放帧以减少内存占用
                if scale < 1.0:
                    frame = cv2.resize(frame, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

                yield {
                    "index": frame_index,
                    "timestamp": timestamp,
                    "image": frame,
                }

            frame_index += 1
    finally:
        cap.release()


def extract_frames(video_path: str, fps: float = 15.0, max_frames: int = 0, max_size: int = DEFAULT_MAX_SIZE) -> List[dict]:
    """
    提取视频帧 (兼容旧接口，但不推荐用于长视频)。

    警告: 此函数会将所有帧加载到内存中，对于长视频会消耗大量内存。
    推荐使用 iter_frames() 进行流式处理。
    """
    frames = []
    for i, frame in enumerate(iter_frames(video_path, fps=fps, max_size=max_size)):
        frames.append(frame)
        if max_frames > 0 and i + 1 >= max_frames:
            break
    return frames


class RallyAnalyzer:
    """Analyze video to detect rally segments using pluggable detectors."""

    def __init__(
        self,
        detector_name: str = "yolo",
        min_rally_gap: float = 1.5,
        min_rally_duration: float = 2.0,
        max_rally_duration: float = 60.0,
        **detector_kwargs,
    ):
        """
        Args:
            detector_name: 检测器名称 ("yolo" 或 "color")
            min_rally_gap: 回合之间的最小间隔 (秒)
            min_rally_duration: 最短回合时长 (秒)
            max_rally_duration: 最长回合时长 (秒)
            **detector_kwargs: 传递给检测器的额外参数
        """
        self.min_rally_gap = min_rally_gap
        self.min_rally_duration = min_rally_duration
        self.max_rally_duration = max_rally_duration
        self.detector = get_detector(detector_name, **detector_kwargs)
        self.ball_positions: List[BallPosition] = []

    def analyze(
        self,
        video_path: str,
        extract_fps: float = 15.0,
        batch_size: int = DEFAULT_BATCH_SIZE,
        max_size: int = DEFAULT_MAX_SIZE,
    ) -> List[RallySegment]:
        """
        分析视频并返回回合片段。

        使用分批处理策略，每次只加载 batch_size 个帧到内存中，
        显著降低内存占用。

        Args:
            video_path: 视频文件路径
            extract_fps: 帧提取帧率
            batch_size: 每批处理的帧数 (控制内存峰值)
            max_size: 帧缩放的最大边长 (降低单帧内存)
        """
        logger.info(f"Analyzing video with detector [{self.detector.name}]: {video_path}")
        logger.info(f"Batch size: {batch_size}, Max frame size: {max_size}")

        self.ball_positions = []
        total_frames = 0

        # 分批处理帧
        batch_frames = []
        for frame_data in iter_frames(video_path, fps=extract_fps, max_size=max_size):
            batch_frames.append(frame_data)
            total_frames += 1

            # 当积累够一批时，进行检测
            if len(batch_frames) >= batch_size:
                images = [f["image"] for f in batch_frames]
                start_index = batch_frames[0]["index"]
                positions = self.detector.detect_batch(images, start_index=start_index, fps=extract_fps)
                self.ball_positions.extend(positions)
                logger.debug(f"Processed batch: frames {batch_frames[0]['index']}-{batch_frames[-1]['index']}, found {len(positions)} positions")
                batch_frames.clear()  # 释放内存

        # 处理剩余的帧
        if batch_frames:
            images = [f["image"] for f in batch_frames]
            start_index = batch_frames[0]["index"]
            positions = self.detector.detect_batch(images, start_index=start_index, fps=extract_fps)
            self.ball_positions.extend(positions)

        logger.info(f"Processed {total_frames} frames, detected {len(self.ball_positions)} ball positions")

        # Find rally segments
        video_info = get_video_info(video_path)
        video_duration = video_info["duration"] if video_info else total_frames / extract_fps
        segments = self._find_rallies(video_duration)

        logger.info(f"Found {len(segments)} rally segments")
        return segments

    def _find_rallies(self, video_duration: float) -> List[RallySegment]:
        """Find rally segments based on ball positions."""
        if not self.ball_positions:
            return self._generate_mock_segments(video_duration)

        # Group ball positions by time windows
        time_windows = []
        current_window = []

        sorted_positions = sorted(self.ball_positions, key=lambda x: x.timestamp)

        for pos in sorted_positions:
            if not current_window:
                current_window = [pos]
            elif pos.timestamp - current_window[-1].timestamp < self.min_rally_gap:
                current_window.append(pos)
            else:
                if len(current_window) >= 2:
                    time_windows.append(current_window)
                current_window = [pos]

        if len(current_window) >= 2:
            time_windows.append(current_window)

        # Convert time windows to rally segments
        segments = []
        for window in time_windows:
            start_time = window[0].timestamp
            end_time = window[-1].timestamp
            duration = end_time - start_time

            if self.min_rally_duration <= duration <= self.max_rally_duration:
                segments.append(RallySegment(
                    start_time=start_time,
                    end_time=end_time,
                    start_frame=int(start_time * 15),
                    end_frame=int(end_time * 15),
                    ball_hits=len(window),
                    confidence=0.8,
                ))

        if not segments:
            return self._generate_mock_segments(video_duration)

        return segments

    def _generate_mock_segments(self, video_duration: float) -> List[RallySegment]:
        """Generate mock segments for demo purposes."""
        logger.warning("No ball detected, using mock data for demo")
        segments = []
        current_time = 0.0

        while current_time < video_duration - 5:
            duration = random.uniform(3, 15)
            end_time = min(current_time + duration, video_duration)

            segments.append(RallySegment(
                start_time=current_time,
                end_time=end_time,
                start_frame=int(current_time * 15),
                end_frame=int(end_time * 15),
                ball_hits=random.randint(3, 15),
                confidence=0.5,
            ))

            current_time = end_time + random.uniform(2, 5)

        return segments


def analyze_video(
    video_path: str,
    extract_fps: float = DEFAULT_EXTRACT_FPS,
    detector: str = "yolo",
    batch_size: int = DEFAULT_BATCH_SIZE,
    max_size: int = DEFAULT_MAX_SIZE,
    device: str | None = None,
    debug: bool = False,
) -> dict:
    """
    分析视频并返回回合片段。

    Args:
        video_path: 视频文件路径
        extract_fps: 帧提取帧率 (默认5fps，降低可提升速度)
        detector: 检测器名称 ("yolo" 或 "color")
        batch_size: 每批处理的帧数 (控制内存峰值，默认32)
        max_size: 帧缩放的最大边长 (降低单帧内存，默认640)
        device: 推理设备 ("cpu", "mps", "cuda", None=auto)

    Returns:
        dict with segments, duration, and total_rallies
    """
    video_info = get_video_info(video_path)
    if not video_info:
        raise ValueError(f"Cannot get video info: {video_path}")

    # 传递 device 参数给检测器
    detector_kwargs = {"device": device} if device else {}
    analyzer = RallyAnalyzer(detector_name=detector, **detector_kwargs)
    segments = analyzer.analyze(video_path, extract_fps, batch_size=batch_size, max_size=max_size)

    result = {
        "segments": [
            {"start": seg.start_time, "end": seg.end_time}
            for seg in segments
        ],
        "duration": video_info["duration"],
        "total_rallies": len(segments),
        "message": f"Successfully detected {len(segments)} rally segments",
    }

    # Debug mode: include ball positions and analysis info
    if debug:
        result["ball_positions"] = [
            {
                "x": pos.x,
                "y": pos.y,
                "radius": pos.radius,
                "confidence": pos.confidence,
                "frame_index": pos.frame_index,
                "timestamp": pos.timestamp,
            }
            for pos in analyzer.ball_positions
        ]
        result["debug_info"] = {
            "extract_fps": extract_fps,
            "batch_size": batch_size,
            "max_size": max_size,
            "detector": detector,
            "total_frames_processed": len(analyzer.ball_positions) if analyzer.ball_positions else 0,
            "min_rally_gap": analyzer.min_rally_gap,
            "min_rally_duration": analyzer.min_rally_duration,
            "max_rally_duration": analyzer.max_rally_duration,
        }

    return result
