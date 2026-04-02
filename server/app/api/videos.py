"""
Video API routes.
"""

from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Request
from fastapi.responses import StreamingResponse
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel
from typing import Optional, List
from pathlib import Path
import uuid
import os
import shutil
from datetime import datetime

from app.api.auth import get_current_user
from app.core.models_db import UserDB, VideoDB
from app.core.database import get_db
from app.core.config import settings
from app.core.ai import get_video_info, analyze_video
from app.core.video import UPLOAD_DIR

router = APIRouter()


# Pydantic models
class VideoResponse(BaseModel):
    id: int
    filename: str
    original_name: str
    size: int
    duration: Optional[float]
    width: Optional[int]
    height: Optional[int]
    created_at: str


class VideoListResponse(BaseModel):
    videos: List[VideoResponse]


class AnalyzeResponse(BaseModel):
    segments: List[dict]
    duration: float
    total_rallies: int
    message: str
    # Debug mode data
    ball_positions: Optional[List[dict]] = None
    debug_info: Optional[dict] = None


@router.post("/upload", response_model=VideoResponse)
async def upload_video(
    file: UploadFile = File(...),
    current_user: UserDB = Depends(get_current_user),
    db = Depends(get_db),
):
    """Upload a video file."""
    # Check file extension
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Allowed: {settings.ALLOWED_EXTENSIONS}"
        )

    # Generate unique filename
    unique_filename = f"{uuid.uuid4()}{ext}"
    file_path = UPLOAD_DIR / unique_filename

    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Get video info
    video_info = get_video_info(str(file_path))

    # Create video record
    video = VideoDB(
        user_id=current_user.id,
        filename=unique_filename,
        original_name=file.filename,
        file_path=str(file_path),
        size=file.size,
        duration=video_info["duration"] if video_info else None,
        width=video_info["width"] if video_info else None,
        height=video_info["height"] if video_info else None,
    )
    db.add(video)
    db.commit()
    db.refresh(video)

    return VideoResponse(
        id=video.id,
        filename=video.filename,
        original_name=video.original_name,
        size=video.size,
        duration=video.duration,
        width=video.width,
        height=video.height,
        created_at=video.created_at.isoformat() if video.created_at else "",
    )


@router.get("", response_model=VideoListResponse)
async def list_videos(
    current_user: UserDB = Depends(get_current_user),
    db = Depends(get_db),
):
    """List all videos for current user."""
    videos = db.query(VideoDB).filter(
        VideoDB.user_id == current_user.id
    ).order_by(VideoDB.created_at.desc()).all()

    return VideoListResponse(
        videos=[
            VideoResponse(
                id=v.id,
                filename=v.filename,
                original_name=v.original_name,
                size=v.size,
                duration=v.duration,
                width=v.width,
                height=v.height,
                created_at=v.created_at.isoformat() if v.created_at else "",
            )
            for v in videos
        ]
    )


@router.get("/{video_id}", response_model=VideoResponse)
async def get_video(
    video_id: int,
    current_user: UserDB = Depends(get_current_user),
    db = Depends(get_db),
):
    """Get video details."""
    video = db.query(VideoDB).filter(
        VideoDB.id == video_id,
        VideoDB.user_id == current_user.id
    ).first()

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    return VideoResponse(
        id=video.id,
        filename=video.filename,
        original_name=video.original_name,
        size=video.size,
        duration=video.duration,
        width=video.width,
        height=video.height,
        created_at=video.created_at.isoformat() if video.created_at else "",
    )


@router.delete("/{video_id}")
async def delete_video(
    video_id: int,
    current_user: UserDB = Depends(get_current_user),
    db = Depends(get_db),
):
    """Delete a video."""
    video = db.query(VideoDB).filter(
        VideoDB.id == video_id,
        VideoDB.user_id == current_user.id
    ).first()

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    # Delete file
    if video.file_path and os.path.exists(video.file_path):
        os.remove(video.file_path)

    # Delete from database
    db.delete(video)
    db.commit()

    return {"message": "Video deleted successfully"}


@router.post("/{video_id}/analyze", response_model=AnalyzeResponse)
async def analyze_video_endpoint(
    video_id: int,
    debug: bool = False,
    current_user: UserDB = Depends(get_current_user),
    db = Depends(get_db),
):
    """Analyze video to detect rally segments."""
    video = db.query(VideoDB).filter(
        VideoDB.id == video_id,
        VideoDB.user_id == current_user.id
    ).first()

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not video.file_path or not os.path.exists(video.file_path):
        raise HTTPException(status_code=400, detail="Video file not found")

    try:
        # 在线程池中运行 CPU 密集型分析任务，避免阻塞事件循环
        result = await run_in_threadpool(analyze_video, video.file_path, debug=debug)
        return AnalyzeResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{video_id}/stream")
async def stream_video(
    video_id: int,
    token: Optional[str] = None,
    db = Depends(get_db),
    request: Request = None,
):
    """
    Stream video file with Range request support.

    Supports token-based auth via query parameter for video players
    that don't send Authorization headers (like ReactPlayer).
    """
    from fastapi import Request
    from fastapi.responses import StreamingResponse

    # 如果提供了 token 参数，验证它
    if token:
        from app.core.auth import decode_access_token
        payload = decode_access_token(token)
        if payload is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")

        # 验证视频属于该用户
        video = db.query(VideoDB).filter(
            VideoDB.id == video_id,
            VideoDB.user_id == int(user_id)
        ).first()
    else:
        # 没有 token 时，仍然允许访问（用于开发/测试）
        video = db.query(VideoDB).filter(VideoDB.id == video_id).first()

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not video.file_path or not os.path.exists(video.file_path):
        raise HTTPException(status_code=404, detail="Video file not found")

    file_size = os.path.getsize(video.file_path)
    file_ext = os.path.splitext(video.file_path)[1].lower()

    # 确定 MIME 类型
    mime_types = {
        ".mp4": "video/mp4",
        ".mov": "video/quicktime",
        ".avi": "video/x-msvideo",
        ".webm": "video/webm",
        ".mkv": "video/x-matroska",
    }
    media_type = mime_types.get(file_ext, "video/mp4")

    # 处理 Range 请求
    range_header = request.headers.get("range") if request else None

    if range_header:
        # 解析 Range 头
        import re
        match = re.match(r"bytes=(\d+)-(\d*)", range_header)
        if match:
            start = int(match.group(1))
            end = int(match.group(2)) if match.group(2) else file_size - 1

            # 确保范围有效
            if start >= file_size or end >= file_size:
                raise HTTPException(status_code=416, detail="Requested Range Not Satisfiable")

            chunk_size = end - start + 1

            def iter_range():
                with open(video.file_path, "rb") as f:
                    f.seek(start)
                    remaining = chunk_size
                    while remaining > 0:
                        read_size = min(8192, remaining)
                        data = f.read(read_size)
                        if not data:
                            break
                        yield data
                        remaining -= len(data)

            headers = {
                "Content-Range": f"bytes {start}-{end}/{file_size}",
                "Accept-Ranges": "bytes",
                "Content-Length": str(chunk_size),
            }
            return StreamingResponse(
                content=iter_range(),
                media_type=media_type,
                headers=headers,
                status_code=206,
            )

    # 没有 Range 请求时返回整个文件
    def iterfile():
        with open(video.file_path, "rb") as f:
            while chunk := f.read(8192):
                yield chunk

    return StreamingResponse(
        content=iterfile(),
        media_type=media_type,
        headers={"Accept-Ranges": "bytes", "Content-Length": str(file_size)},
    )
