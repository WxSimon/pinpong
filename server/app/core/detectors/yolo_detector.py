"""
基于 YOLO 的乒乓球检测器

支持 YOLO11 和 YOLOv8 模型，支持自定义训练的乒乓球检测模型。
优化版本：支持 MPS/GPU 加速，降低推理分辨率以提升速度。
"""

import logging
import cv2
import numpy as np

from .base import BallDetectorBase, BallPosition

logger = logging.getLogger(__name__)


class YOLODetector(BallDetectorBase):
    """基于 YOLO 的乒乓球检测器"""

    # COCO 数据集中 sports ball 的类别 ID
    SPORTS_BALL_CLASS = 32

    def __init__(
        self,
        model_size: str = "n",
        model_path: str | None = None,
        confidence: float = 0.3,
        target_classes: list[int] | None = None,
        device: str | None = None,
        input_size: int = 640,
    ):
        """
        Args:
            model_size: YOLO 模型大小 ("n", "s", "m", "l", "x")
            model_path: 自定义模型路径 (优先于 model_size)
            confidence: 检测置信度阈值
            target_classes: 目标类别 ID 列表，默认 [32] (sports ball)
            device: 推理设备 ("cpu", "mps", "cuda", None=auto)
            input_size: 推理输入分辨率 (640px)
        """
        self.model_size = model_size
        self.model_path = model_path
        self.confidence = confidence
        self.target_classes = target_classes or [self.SPORTS_BALL_CLASS]
        self.device = device
        self.input_size = input_size
        self._model = None
        self._model_name = None
        self._device = None

    @property
    def name(self) -> str:
        if self._model_name:
            return self._model_name.replace(".pt", "")
        return f"yolo11{self.model_size}"

    def _load_model(self):
        """延迟加载模型"""
        if self._model is not None:
            return

        from ultralytics import YOLO

        # 选择模型名称 - 优先使用 YOLO11
        if self.model_path:
            model_name = self.model_path
            logger.info(f"Loading custom YOLO model: {model_name}")
        else:
            # 优先尝试 YOLO11
            model_name = f"yolo11{self.model_size}.pt"
            logger.info(f"Loading YOLO11 model: {model_name}")

        self._model = YOLO(model_name)
        self._model_name = model_name

        # 设置设备
        if self.device:
            self._device = self.device
        else:
            # 自动检测设备
            # 注意: MPS 不支持 torchvision::nms 操作，暂时使用 CPU
            # TODO: 当 PyTorch MPS 支持完善后可以启用
            self._device = "cpu"
            # import torch
            # if torch.backends.mps.is_available():
            #     self._device = "mps"
            # elif torch.cuda.is_available():
            #     self._device = "cuda"
            # else:
            #     self._device = "cpu"
        logger.info(f"Using device: {self._device}")

    def detect(self, frame: np.ndarray, frame_index: int = 0, timestamp: float = 0.0) -> list[BallPosition]:
        self._load_model()

        results = self._model(
            frame,
            classes=self.target_classes,
            conf=self.confidence,
            verbose=False,
            device=self._device,
            imgsz=self.input_size,
        )

        detections = []
        for result in results:
            boxes = result.boxes
            if boxes is None:
                continue

            for box in boxes:
                xyxy = box.xyxy[0].cpu().numpy()
                x1, y1, x2, y2 = xyxy
                center_x = (x1 + x2) / 2
                center_y = (y1 + y2) / 2
                radius = min(x2 - x1, y2 - y1) / 2
                conf = float(box.conf[0])

                detections.append(BallPosition(
                    x=float(center_x),
                    y=float(center_y),
                    radius=float(radius),
                    confidence=conf,
                    frame_index=frame_index,
                    timestamp=timestamp,
                ))

        return detections

    def detect_batch(self, frames: list[np.ndarray], start_index: int = 0, fps: float = 30.0) -> list[BallPosition]:
        self._load_model()

        all_positions = []

        # YOLO 支持批量推理，直接传入所有帧
        results = self._model(
            frames,
            classes=self.target_classes,
            conf=self.confidence,
            verbose=False,
            device=self._device,
            imgsz=self.input_size,
        )

        for i, result in enumerate(results):
            frame_index = start_index + i
            timestamp = frame_index / fps

            if result.boxes is None:
                continue

            for box in result.boxes:
                xyxy = box.xyxy[0].cpu().numpy()
                x1, y1, x2, y2 = xyxy
                center_x = (x1 + x2) / 2
                center_y = (y1 + y2) / 2
                radius = min(x2 - x1, y2 - y1) / 2
                conf = float(box.conf[0])

                all_positions.append(BallPosition(
                    x=float(center_x),
                    y=float(center_y),
                    radius=float(radius),
                    confidence=conf,
                    frame_index=frame_index,
                    timestamp=timestamp,
                ))

        return all_positions
