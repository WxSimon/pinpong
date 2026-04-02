# 乒乓球视频 AI 分析逻辑

本文档描述了 `server/app/core/ai.py` 中乒乓球视频分析的核心逻辑。

## 架构概览

```
┌─────────────────────────────────────────────────────────────────┐
│                         API Layer                                │
│  POST /api/videos/{id}/analyze                                   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      analyze_video()                             │
│  入口函数，协调视频信息获取和分析流程                              │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     RallyAnalyzer                                │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │ iter_frames() │ -> │  Detector    │ -> │ _find_rallies()  │  │
│  │ 帧提取生成器   │    │ YOLO/Color   │    │ 回合识别算法      │  │
│  └──────────────┘    └──────────────┘    └──────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                       输出结果                                    │
│  - segments: [{start, end}, ...]  回合时间片段                   │
│  - ball_positions: [{x, y, timestamp, ...}]  球位置 (debug模式)  │
└─────────────────────────────────────────────────────────────────┘
```

## 1. 帧提取 (Frame Extraction)

### 1.1 流式帧提取

使用生成器模式逐帧读取视频，避免一次性加载所有帧到内存：

```python
def iter_frames(video_path: str, fps: float = 5.0, max_size: int = 640):
    """
    流式读取视频帧

    Args:
        video_path: 视频文件路径
        fps: 提取帧率 (默认 5fps，即每秒提取5帧)
        max_size: 帧的最大边长，超过会被缩放 (默认640px)
    """
    cap = cv2.VideoCapture(video_path)
    video_fps = cap.get(cv2.CAP_PROP_FPS)  # 原始视频帧率

    # 计算帧间隔：原始30fps -> 提取5fps，间隔=6
    frame_interval = int(video_fps / fps)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_index % frame_interval == 0:
            # 缩放帧以减少内存占用
            if scale < 1.0:
                frame = cv2.resize(frame, ...)

            yield {
                "index": frame_index,
                "timestamp": frame_index / video_fps,
                "image": frame,
            }
```

**关键参数:**
- `fps=5.0`: 降低提取帧率从30fps到5fps，减少6倍处理量
- `max_size=640`: 将1080p视频缩放到640px，减少约9倍像素量

### 1.2 批处理策略

为避免内存溢出，采用分批处理：

```python
batch_size = 32  # 每批处理32帧

batch_frames = []
for frame_data in iter_frames(video_path):
    batch_frames.append(frame_data)

    if len(batch_frames) >= batch_size:
        # 批量检测
        positions = detector.detect_batch(batch_frames)
        ball_positions.extend(positions)
        batch_frames.clear()  # 释放内存
```

## 2. 球检测 (Ball Detection)

### 2.1 检测器架构

采用插件化设计，支持多种检测器：

```python
class BallDetectorBase(ABC):
    @abstractmethod
    def detect(self, frame: np.ndarray) -> list[BallPosition]:
        """单帧检测"""
        ...

    @abstractmethod
    def detect_batch(self, frames: list[np.ndarray]) -> list[BallPosition]:
        """批量检测 (更高效)"""
        ...

@dataclass
class BallPosition:
    x: float          # 球心 X 坐标
    y: float          # 球心 Y 坐标
    radius: float     # 球的半径
    confidence: float # 检测置信度 (0-1)
    frame_index: int  # 帧序号
    timestamp: float  # 时间戳 (秒)
```

### 2.2 YOLO 检测器

使用 YOLO11n 模型检测乒乓球：

```python
class YOLODetector(BallDetectorBase):
    SPORTS_BALL_CLASS = 32  # COCO 数据集中的 sports ball 类别

    def detect_batch(self, frames, start_index, fps):
        # 加载模型 (延迟加载)
        model = YOLO("yolo11n.pt")

        # 批量推理
        results = model(
            frames,
            classes=[32],      # 只检测 sports ball
            conf=0.3,          # 置信度阈值 30%
            imgsz=640,         # 推理分辨率
            device="cpu",      # 使用 CPU (MPS 有兼容性问题)
        )

        positions = []
        for result in results:
            for box in result.boxes:
                # 计算球心和半径
                x1, y1, x2, y2 = box.xyxy[0]
                center_x = (x1 + x2) / 2
                center_y = (y1 + y2) / 2
                radius = min(x2 - x1, y2 - y1) / 2

                positions.append(BallPosition(...))

        return positions
```

**当前限制:**
- YOLO11n 是通用模型，对乒乓球检测效果一般
- 使用 COCO 的 "sports ball" 类别，非专门针对乒乓球训练
- MPS (Apple Silicon GPU) 有 NMS 兼容性问题，暂时用 CPU

## 3. 回合识别 (Rally Segmentation)

### 3.1 算法原理

将连续的球位置按时间聚合成回合片段：

```
时间轴:  0----5----10---15---20---25---30---35---40 (秒)
球位置:  ●●●●      ●●●●●●      ●●●●●●●
         └─回合1─┘  └─回合2──┘  └─回合3───┘
              ↑ 间隔 > min_rally_gap 时分割
```

### 3.2 聚类算法

```python
def _find_rallies(self, video_duration: float) -> list[RallySegment]:
    # 1. 按时间排序球位置
    sorted_positions = sorted(ball_positions, key=lambda x: x.timestamp)

    # 2. 基于时间间隔聚类
    time_windows = []
    current_window = []

    for pos in sorted_positions:
        if not current_window:
            current_window = [pos]
        elif pos.timestamp - current_window[-1].timestamp < min_rally_gap:
            # 间隔小于阈值，属于同一回合
            current_window.append(pos)
        else:
            # 间隔大于阈值，开始新回合
            if len(current_window) >= 2:
                time_windows.append(current_window)
            current_window = [pos]

    # 3. 转换为回合片段
    segments = []
    for window in time_windows:
        duration = window[-1].timestamp - window[0].timestamp

        # 过滤太短或太长的回合
        if min_rally_duration <= duration <= max_rally_duration:
            segments.append(RallySegment(
                start_time=window[0].timestamp,
                end_time=window[-1].timestamp,
                ball_hits=len(window),
            ))

    return segments
```

### 3.3 关键参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `min_rally_gap` | 1.5s | 回合之间的最小间隔，超过此值认为新回合开始 |
| `min_rally_duration` | 2.0s | 最短回合时长，过滤掉太短的片段 |
| `max_rally_duration` | 60.0s | 最长回合时长，过滤掉异常长的片段 |

## 4. 性能优化总结

| 优化项 | 原始 | 优化后 | 提升 |
|--------|------|--------|------|
| 帧提取 | 30fps | 5fps | 6x 速度提升 |
| 帧分辨率 | 1080p | 640px | ~9x 内存减少 |
| 处理方式 | 全量加载 | 流式+批处理 | ~1000x 内存减少 |
| 内存峰值 | ~27GB (5分钟视频) | ~30MB | 可处理任意长视频 |

## 5. 调试模式

启用 `debug=True` 时，API 会返回额外信息：

```python
{
    "segments": [{"start": 0.5, "end": 5.2}, ...],
    "ball_positions": [
        {"x": 320, "y": 240, "confidence": 0.85, "timestamp": 0.2},
        ...
    ],
    "debug_info": {
        "extract_fps": 5.0,
        "detector": "yolo",
        "total_frames_processed": 150,
        "min_rally_gap": 1.5,
        ...
    }
}
```

前端可通过这些数据可视化检测效果，帮助调整参数。

## 6. 改进方向

1. **模型优化**: 训练专门针对乒乓球的 YOLO 模型
2. **GPU 加速**: 解决 MPS 兼容性问题，或支持 CUDA
3. **轨迹追踪**: 使用球的位置轨迹来提高检测准确性
4. **音频分析**: 结合击球声音来辅助识别回合边界
5. **参数自适应**: 根据视频特征自动调整检测参数
