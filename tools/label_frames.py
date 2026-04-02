#!/usr/bin/python3
"""
视频帧提取工具

将视频按指定间隔提取帧保存为图片，用于数据标注。

使用方法:
    python tools/label_frames.py
    python tools/label_frames.py --video /path/to/video.mp4 --output ./frames --fps 2
"""

import cv2
import os
import argparse
from pathlib import Path


def extract_frames(video_path: str, output_dir: str, extract_fps: float = 1.0):
    """
    从视频中提取帧

    Args:
        video_path: 视频文件路径
        output_dir: 输出目录
        extract_fps: 提取帧率 (每秒提取多少张图片)
    """
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)

    # 打开视频
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"错误: 无法打开视频 {video_path}")
        return

    video_fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    duration = total_frames / video_fps

    # 计算提取间隔
    frame_interval = int(video_fps / extract_fps) if extract_fps < video_fps else 1

    print(f"视频信息:")
    print(f"  文件: {video_path}")
    print(f"  帧率: {video_fps:.2f} fps")
    print(f"  总帧数: {total_frames}")
    print(f"  时长: {duration:.1f} 秒")
    print()
    print(f"提取设置:")
    print(f"  提取帧率: {extract_fps} fps (每秒 {extract_fps} 张)")
    print(f"  帧间隔: 每 {frame_interval} 帧提取 1 帧")
    print(f"  预计输出: {int(total_frames / frame_interval)} 张图片")
    print(f"  输出目录: {output_dir}")
    print()
    print("开始提取...")

    frame_idx = 0
    saved_count = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % frame_interval == 0:
            output_path = os.path.join(output_dir, f"frame_{saved_count:05d}.jpg")
            cv2.imwrite(output_path, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
            saved_count += 1

            if saved_count % 100 == 0:
                progress = (frame_idx / total_frames) * 100
                print(f"  进度: {progress:.1f}% | 已保存: {saved_count} 张")

        frame_idx += 1

    cap.release()

    print()
    print("=" * 50)
    print(f"完成!")
    print(f"  提取帧数: {saved_count}")
    print(f"  保存位置: {output_dir}")
    print("=" * 50)


def main():
    parser = argparse.ArgumentParser(description='视频帧提取工具')
    parser.add_argument('--video', '-v', type=str,
                       default="/Users/simon/Downloads/dji_mimo_20260106_201206_0_1767712485796_video.mp4",
                       help='视频文件路径')
    parser.add_argument('--output', '-o', type=str,
                       default="/Users/simon/Documents/code/side-project/pinpong/labeling_frames",
                       help='输出目录')
    parser.add_argument('--fps', '-f', type=float, default=10.0,
                       help='提取帧率 (每秒提取多少张图片，默认 1.0)')

    args = parser.parse_args()

    extract_frames(args.video, args.output, args.fps)


if __name__ == "__main__":
    main()
