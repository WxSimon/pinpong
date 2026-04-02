"""
乒乓球检测器插件模块

支持多种检测器：
- ColorDetector: 基于 OpenCV 颜色+形状检测 (原有方案)
- YOLODetector: 基于 YOLOv8 的深度学习检测 (推荐)
"""

from .base import BallDetectorBase, BallPosition
from .yolo_detector import YOLODetector
from .color_detector import ColorDetector

# 检测器注册表
DETECTORS = {
    "yolo": YOLODetector,
    "color": ColorDetector,
}


def get_detector(name: str = "yolo", **kwargs) -> BallDetectorBase:
    """
    获取检测器实例

    Args:
        name: 检测器名称 ("yolo" 或 "color")
        **kwargs: 传递给检测器的参数

    Returns:
        检测器实例

    Example:
        detector = get_detector("yolo", model_size="n")
        positions = detector.detect(frame)
    """
    if name not in DETECTORS:
        raise ValueError(f"Unknown detector: {name}. Available: {list(DETECTORS.keys())}")

    return DETECTORS[name](**kwargs)


__all__ = [
    "BallDetectorBase",
    "BallPosition",
    "YOLODetector",
    "ColorDetector",
    "get_detector",
    "DETECTORS",
]
