#!/usr/bin/env python3
"""
乒乓球检测调试工具

功能：
1. 加载本地视频
2. 使用 YOLO 检测乒乓球
3. 识别回合片段
4. 在视频上渲染检测结果（球位置、置信度、回合边界）
5. 输出带标注的视频

使用方法：
    python tools/debug_detector.py /path/to/video.mp4
    python tools/debug_detector.py /path/to/video.mp4 --output annotated.mp4
    python tools/debug_detector.py /path/to/video.mp4 --no-save --show  # 实时预览不保存
"""

import argparse
import cv2
import numpy as np
import sys
import os
from pathlib import Path
from dataclasses import dataclass
from typing import List, Optional
import time

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent.parent / "server"))

from app.core.detectors import YOLODetector, BallPosition
from app.core.ai import RallySegment, get_video_info


@dataclass
class DebugConfig:
    """调试配置"""
    # 检测参数
    extract_fps: float = 5.0
    confidence_threshold: float = 0.3
    model_size: str = "n"

    # 回合识别参数
    min_rally_gap: float = 1.5
    min_rally_duration: float = 2.0
    max_rally_duration: float = 60.0

    # 可视化参数
    ball_radius_scale: float = 1.0
    show_confidence: bool = True
    show_timeline: bool = True
    show_frame_info: bool = True


class DebugDetector:
    """调试检测器"""

    def __init__(self, config: DebugConfig):
        self.config = config
        self.detector = YOLODetector(
            model_size=config.model_size,
            confidence=config.confidence_threshold,
        )
        self.ball_positions: List[BallPosition] = []
        self.segments: List[RallySegment] = []
        self.video_info: Optional[dict] = None

    def analyze(self, video_path: str) -> None:
        """分析视频"""
        print(f"\n{'='*60}")
        print(f"分析视频: {video_path}")
        print(f"{'='*60}")

        # 获取视频信息
        self.video_info = get_video_info(video_path)
        if not self.video_info:
            raise ValueError(f"无法读取视频: {video_path}")

        print(f"\n视频信息:")
        print(f"  分辨率: {self.video_info['width']}x{self.video_info['height']}")
        print(f"  帧率: {self.video_info['fps']:.2f} fps")
        print(f"  时长: {self.video_info['duration']:.2f} 秒")
        print(f"  总帧数: {self.video_info['frame_count']}")

        # 检测球位置
        print(f"\n开始检测 (提取帧率: {self.config.extract_fps} fps)...")
        start_time = time.time()
        self.ball_positions = self._detect_balls(video_path)
        detect_time = time.time() - start_time
        print(f"检测完成: {len(self.ball_positions)} 个球位置, 耗时 {detect_time:.2f}s")

        # 识别回合
        print(f"\n识别回合 (间隔阈值: {self.config.min_rally_gap}s)...")
        self.segments = self._find_rallies()
        print(f"识别完成: {len(self.segments)} 个回合")

        # 打印回合信息
        self._print_segments()

    def _detect_balls(self, video_path: str) -> List[BallPosition]:
        """检测所有球位置"""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"无法打开视频: {video_path}")

        video_fps = cap.get(cv2.CAP_PROP_FPS)
        frame_interval = int(video_fps / self.config.extract_fps) if self.config.extract_fps < video_fps else 1

        positions = []
        frame_index = 0
        detected_frames = 0

        # 计算缩放比例
        original_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        original_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        scale = 1.0
        if max(original_width, original_height) > 640:
            scale = 640 / max(original_width, original_height)

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_index % frame_interval == 0:
                timestamp = frame_index / video_fps

                # 缩放帧
                if scale < 1.0:
                    display_frame = cv2.resize(frame, None, fx=scale, fy=scale)
                else:
                    display_frame = frame

                # 检测
                detections = self.detector.detect(display_frame, frame_index, timestamp)

                # 将坐标缩放回原始尺寸
                for det in detections:
                    det.x = det.x / scale
                    det.y = det.y / scale
                    det.radius = det.radius / scale

                positions.extend(detections)
                detected_frames += 1

                # 显示进度
                if detected_frames % 50 == 0:
                    print(f"  已处理 {detected_frames} 帧, 检测到 {len(positions)} 个球")

            frame_index += 1

        cap.release()
        return positions

    def _find_rallies(self) -> List[RallySegment]:
        """识别回合片段"""
        if not self.ball_positions:
            return []

        # 按时间排序
        sorted_positions = sorted(self.ball_positions, key=lambda x: x.timestamp)

        # 按时间间隔分组
        time_windows = []
        current_window = []

        for pos in sorted_positions:
            if not current_window:
                current_window = [pos]
            elif pos.timestamp - current_window[-1].timestamp < self.config.min_rally_gap:
                current_window.append(pos)
            else:
                if len(current_window) >= 2:
                    time_windows.append(current_window)
                current_window = [pos]

        if len(current_window) >= 2:
            time_windows.append(current_window)

        # 转换为回合片段
        segments = []
        for window in time_windows:
            start_time = window[0].timestamp
            end_time = window[-1].timestamp
            duration = end_time - start_time

            if self.config.min_rally_duration <= duration <= self.config.max_rally_duration:
                segments.append(RallySegment(
                    start_time=start_time,
                    end_time=end_time,
                    start_frame=int(start_time * self.video_info['fps']),
                    end_frame=int(end_time * self.video_info['fps']),
                    ball_hits=len(window),
                    confidence=0.8,
                ))

        return segments

    def _print_segments(self):
        """打印回合信息"""
        if not self.segments:
            print("\n未检测到有效回合")
            return

        print(f"\n回合列表:")
        print(f"{'序号':<6} {'开始时间':<12} {'结束时间':<12} {'时长':<10} {'球数':<8}")
        print("-" * 50)

        total_duration = 0
        for i, seg in enumerate(self.segments):
            duration = seg.end_time - seg.start_time
            total_duration += duration
            print(f"{i+1:<6} {seg.start_time:<12.2f} {seg.end_time:<12.2f} {duration:<10.2f} {seg.ball_hits:<8}")

        print("-" * 50)
        print(f"总计: {len(self.segments)} 个回合, 总时长 {total_duration:.2f}s")

    def render_video(self, video_path: str, output_path: str, show_preview: bool = False) -> None:
        """渲染带标注的视频"""
        if not self.video_info:
            raise ValueError("请先调用 analyze() 方法")

        print(f"\n渲染标注视频...")

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"无法打开视频: {video_path}")

        # 视频写入器
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

        # 按帧索引组织球位置
        ball_by_frame = {}
        for pos in self.ball_positions:
            if pos.frame_index not in ball_by_frame:
                ball_by_frame[pos.frame_index] = []
            ball_by_frame[pos.frame_index].append(pos)

        frame_index = 0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        # 颜色定义
        COLORS = {
            'ball_high': (0, 255, 0),      # 高置信度 - 绿色
            'ball_mid': (0, 255, 255),     # 中置信度 - 黄色
            'ball_low': (0, 0, 255),       # 低置信度 - 红色
            'rally_active': (0, 200, 0),   # 当前回合 - 绿色
            'rally_inactive': (100, 100, 100),  # 非当前回合 - 灰色
            'text': (255, 255, 255),       # 文字 - 白色
            'text_bg': (0, 0, 0),          # 文字背景 - 黑色
        }

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            timestamp = frame_index / fps

            # 获取当前帧的球位置
            frame_balls = ball_by_frame.get(frame_index, [])

            # 判断当前是否在回合中
            current_segment = None
            segment_index = -1
            for i, seg in enumerate(self.segments):
                if seg.start_time <= timestamp <= seg.end_time:
                    current_segment = seg
                    segment_index = i
                    break

            # 绘制球位置
            for ball in frame_balls:
                # 根据置信度选择颜色
                if ball.confidence >= 0.7:
                    color = COLORS['ball_high']
                elif ball.confidence >= 0.4:
                    color = COLORS['ball_mid']
                else:
                    color = COLORS['ball_low']

                center = (int(ball.x), int(ball.y))
                radius = max(5, int(ball.radius * self.config.ball_radius_scale))

                # 绘制球
                cv2.circle(frame, center, radius, color, 2)
                cv2.circle(frame, center, 3, color, -1)

                # 显示置信度
                if self.config.show_confidence:
                    conf_text = f"{ball.confidence:.0%}"
                    cv2.putText(frame, conf_text, (center[0] + radius + 5, center[1]),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.4, color, 1)

            # 绘制信息面板
            if self.config.show_frame_info:
                # 顶部信息栏
                info_height = 60
                overlay = frame.copy()
                cv2.rectangle(overlay, (0, 0), (width, info_height), COLORS['text_bg'], -1)
                cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

                y_offset = 20
                # 帧信息
                cv2.putText(frame, f"Frame: {frame_index}/{total_frames}", (10, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLORS['text'], 1)
                cv2.putText(frame, f"Time: {timestamp:.2f}s", (200, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLORS['text'], 1)

                # 当前检测信息
                y_offset = 40
                cv2.putText(frame, f"Balls detected: {len(frame_balls)}", (10, y_offset),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLORS['text'], 1)

                # 当前回合信息
                if current_segment:
                    rally_text = f"RALLY {segment_index + 1}/{len(self.segments)}"
                    cv2.putText(frame, rally_text, (200, y_offset),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.5, COLORS['rally_active'], 1)

                    # 回合进度条
                    bar_width = 200
                    bar_height = 10
                    bar_x = 400
                    bar_y = 32
                    progress = (timestamp - current_segment.start_time) / (current_segment.end_time - current_segment.start_time)

                    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height),
                                 (50, 50, 50), -1)
                    cv2.rectangle(frame, (bar_x, bar_y), (bar_x + int(bar_width * progress), bar_y + bar_height),
                                 COLORS['rally_active'], -1)

            # 绘制时间线
            if self.config.show_timeline:
                timeline_height = 30
                timeline_y = height - timeline_height

                # 背景
                overlay = frame.copy()
                cv2.rectangle(overlay, (0, timeline_y), (width, height), COLORS['text_bg'], -1)
                cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

                # 绘制回合块
                for i, seg in enumerate(self.segments):
                    start_x = int((seg.start_time / self.video_info['duration']) * width)
                    end_x = int((seg.end_time / self.video_info['duration']) * width)

                    # 判断是否是当前回合
                    if seg.start_time <= timestamp <= seg.end_time:
                        color = COLORS['rally_active']
                    else:
                        color = COLORS['rally_inactive']

                    cv2.rectangle(frame, (start_x, timeline_y + 5), (end_x, height - 5), color, -1)

                # 绘制当前位置指示器
                current_x = int((timestamp / self.video_info['duration']) * width)
                cv2.line(frame, (current_x, timeline_y), (current_x, height), (255, 255, 255), 2)

            # 写入帧
            out.write(frame)

            # 实时预览
            if show_preview:
                preview = cv2.resize(frame, (960, 540))
                cv2.imshow('Debug Detector', preview)
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break

            frame_index += 1

            # 进度显示
            if frame_index % 100 == 0:
                print(f"  渲染进度: {frame_index}/{total_frames} ({frame_index/total_frames*100:.1f}%)")

        cap.release()
        out.release()
        if show_preview:
            cv2.destroyAllWindows()

        print(f"\n渲染完成: {output_path}")
        print(f"输出文件大小: {os.path.getsize(output_path) / 1024 / 1024:.2f} MB")


def main():
    parser = argparse.ArgumentParser(
        description='乒乓球检测调试工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s video.mp4                           # 分析并保存标注视频
  %(prog)s video.mp4 -o annotated.mp4          # 指定输出文件名
  %(prog)s video.mp4 --show                    # 实时预览
  %(prog)s video.mp4 --no-save --show          # 只预览不保存
  %(prog)s video.mp4 --fps 10 --gap 2.0        # 调整检测参数
        """
    )

    parser.add_argument('video', help='输入视频文件路径')
    parser.add_argument('-o', '--output', help='输出视频文件路径 (默认: annotated_<input>.mp4)')
    parser.add_argument('--no-save', action='store_true', help='不保存输出视频')
    parser.add_argument('--show', action='store_true', help='实时预览')

    # 检测参数
    parser.add_argument('--fps', type=float, default=5.0, help='提取帧率 (默认: 5.0)')
    parser.add_argument('--conf', type=float, default=0.3, help='置信度阈值 (默认: 0.3)')
    parser.add_argument('--model', default='n', choices=['n', 's', 'm', 'l', 'x'],
                       help='YOLO 模型大小 (默认: n)')

    # 回合识别参数
    parser.add_argument('--gap', type=float, default=1.5, help='回合间隔阈值/秒 (默认: 1.5)')
    parser.add_argument('--min-duration', type=float, default=2.0, help='最短回合时长/秒 (默认: 2.0)')
    parser.add_argument('--max-duration', type=float, default=60.0, help='最长回合时长/秒 (默认: 60.0)')

    args = parser.parse_args()

    # 检查输入文件
    if not os.path.exists(args.video):
        print(f"错误: 文件不存在: {args.video}")
        sys.exit(1)

    # 设置输出路径
    if args.no_save:
        output_path = None
    elif args.output:
        output_path = args.output
    else:
        input_name = Path(args.video).stem
        input_dir = Path(args.video).parent
        output_path = str(input_dir / f"{input_name}_annotated.mp4")

    # 创建配置
    config = DebugConfig(
        extract_fps=args.fps,
        confidence_threshold=args.conf,
        model_size=args.model,
        min_rally_gap=args.gap,
        min_rally_duration=args.min_duration,
        max_rally_duration=args.max_duration,
    )

    # 打印配置
    print("\n检测配置:")
    print(f"  提取帧率: {config.extract_fps} fps")
    print(f"  置信度阈值: {config.confidence_threshold}")
    print(f"  YOLO 模型: yolo11{config.model_size}")
    print(f"  回合间隔: {config.min_rally_gap}s")
    print(f"  回合时长范围: {config.min_rally_duration}s - {config.max_rally_duration}s")

    # 运行检测
    detector = DebugDetector(config)
    detector.analyze(args.video)

    # 渲染输出
    if output_path:
        detector.render_video(args.video, output_path, show_preview=args.show)
    elif args.show:
        # 创建临时输出用于预览
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.mp4', delete=False) as f:
            temp_output = f.name
        detector.render_video(args.video, temp_output, show_preview=True)
        os.unlink(temp_output)


if __name__ == '__main__':
    main()
