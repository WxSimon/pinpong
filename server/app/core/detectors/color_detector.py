"""
基于 OpenCV 颜色+形状的乒乓球检测器 (原有方案)

使用 HSV 颜色空间过滤白色区域，再通过轮廓检测和圆形度判断乒乓球。
"""

import logging

import cv2
import numpy as np

from .base import BallDetectorBase, BallPosition

logger = logging.getLogger(__name__)


class ColorDetector(BallDetectorBase):
    """基于 OpenCV 颜色和形状检测乒乓球"""

    def __init__(
        self,
        min_radius: int = 5,
        max_radius: int = 25,
        h_min: int = 0,
        h_max: int = 180,
        s_min: int = 0,
        s_max: int = 50,
        v_min: int = 200,
        v_max: int = 255,
    ):
        self.min_radius = min_radius
        self.max_radius = max_radius
        self.h_min = h_min
        self.h_max = h_max
        self.s_min = s_min
        self.s_max = s_max
        self.v_min = v_min
        self.v_max = v_max

    @property
    def name(self) -> str:
        return "color"

    def detect(self, frame: np.ndarray, frame_index: int = 0, timestamp: float = 0.0) -> list[BallPosition]:
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        mask = cv2.inRange(
            hsv,
            (self.h_min, self.s_min, self.v_min),
            (self.h_max, self.s_max, self.v_max),
        )

        kernel = np.ones((3, 3), np.uint8)
        mask = cv2.erode(mask, kernel, iterations=1)
        mask = cv2.dilate(mask, kernel, iterations=1)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        detections = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < 10:
                continue

            x, y, w, h = cv2.boundingRect(contour)
            radius = min(w, h) / 2

            if radius < self.min_radius or radius > self.max_radius:
                continue

            center_x = x + w / 2
            center_y = y + h / 2

            perimeter = cv2.arcLength(contour, True)
            if perimeter == 0:
                continue

            circularity = 4 * np.pi * area / (perimeter * perimeter)
            confidence = min(circularity * 0.7 + 0.3, 1.0)

            detections.append(BallPosition(
                x=center_x,
                y=center_y,
                radius=radius,
                confidence=confidence,
                frame_index=frame_index,
                timestamp=timestamp,
            ))

        return detections

    def detect_batch(self, frames: list[np.ndarray], start_index: int = 0, fps: float = 30.0) -> list[BallPosition]:
        all_positions = []
        for i, frame in enumerate(frames):
            frame_index = start_index + i
            timestamp = frame_index / fps
            positions = self.detect(frame, frame_index=frame_index, timestamp=timestamp)
            all_positions.extend(positions)
        return all_positions
