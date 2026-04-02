"""
检测器基类 - 定义统一的检测器接口

所有检测器插件都需要继承此基类并实现 detect 方法。
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import numpy as np


@dataclass
class BallPosition:
    """检测到的球位置"""

    x: float
    y: float
    radius: float = 0.0
    confidence: float = 0.0
    frame_index: int = 0
    timestamp: float = 0.0


class BallDetectorBase(ABC):
    """乒乓球检测器基类"""

    @abstractmethod
    def detect(self, frame: np.ndarray, frame_index: int = 0, timestamp: float = 0.0) -> list[BallPosition]:
        """
        检测帧中的乒乓球

        Args:
            frame: BGR 格式的视频帧 (OpenCV 默认格式)
            frame_index: 帧序号
            timestamp: 帧时间戳 (秒)

        Returns:
            检测到的球位置列表
        """
        ...

    @abstractmethod
    def detect_batch(self, frames: list[np.ndarray], start_index: int = 0, fps: float = 30.0) -> list[BallPosition]:
        """
        批量检测多帧中的乒乓球

        Args:
            frames: BGR 格式的视频帧列表
            start_index: 起始帧序号
            fps: 视频帧率

        Returns:
            所有帧中检测到的球位置列表
        """
        ...

    @property
    @abstractmethod
    def name(self) -> str:
        """检测器名称"""
        ...
