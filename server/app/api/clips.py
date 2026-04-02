"""
Clip API routes.
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel
from typing import List, Optional
from pathlib import Path
import uuid
import logging

from app.api.auth import get_current_user
from app.core.models_db import UserDB, VideoDB, ClipDB, ClipStatus
from app.core.database import get_db, SessionLocal
from app.core.video import process_clip, OUTPUT_DIR

router = APIRouter()
logger = logging.getLogger(__name__)


# Pydantic models
class Segment(BaseModel):
    start: float
    end: float


class ClipCreate(BaseModel):
    video_id: int
    segments: List[dict]


class ClipResponse(BaseModel):
    id: int
    video_id: int
    status: str
    filename: Optional[str]
    segments: List[dict]
    error_message: Optional[str]


async def process_clip_task(
    clip_id: int,
    video_path: str,
    segments: List[dict],
):
    """Background task to process a clip."""
    db = SessionLocal()
    try:
        # Update status
        clip = db.query(ClipDB).filter(ClipDB.id == clip_id).first()
        if clip:
            clip.status = ClipStatus.PROCESSING
            db.commit()

        # Generate output filename
        output_filename = f"clip_{uuid.uuid4().hex[:8]}"

        # Process clip
        output_path = await process_clip(video_path, segments, output_filename)

        if output_path and clip:
            clip.status = ClipStatus.COMPLETED
            clip.filename = str(Path(output_path).name)
            db.commit()
            logger.info(f"Clip {clip_id} completed")
        elif clip:
            clip.status = ClipStatus.FAILED
            clip.error_message = "Failed to process clip"
            db.commit()
    except Exception as e:
        logger.error(f"Error processing clip {clip_id}: {e}")
        clip = db.query(ClipDB).filter(ClipDB.id == clip_id).first()
        if clip:
            clip.status = ClipStatus.FAILED
            clip.error_message = str(e)
            db.commit()
    finally:
        db.close()


@router.post("/create", response_model=ClipResponse)
async def create_clip(
    background_tasks: BackgroundTasks,
    clip_data: ClipCreate,
    current_user: UserDB = Depends(get_current_user),
    db = Depends(get_db),
):
    """Create a clip from selected segments."""
    # Check video exists
    video = db.query(VideoDB).filter(
        VideoDB.id == clip_data.video_id,
        VideoDB.user_id == current_user.id
    ).first()

    if not video:
        raise HTTPException(status_code=404, detail="Video not found")

    if not clip_data.segments:
        raise HTTPException(status_code=400, detail="No segments provided")

    # Create clip record
    clip = ClipDB(
        user_id=current_user.id,
        video_id=clip_data.video_id,
        segments=clip_data.segments,
        status=ClipStatus.PENDING,
    )
    db.add(clip)
    db.commit()
    db.refresh(clip)

    # Start background processing
    background_tasks.add_task(
        process_clip_task,
        clip.id,
        video.file_path,
        clip_data.segments,
    )

    return ClipResponse(
        id=clip.id,
        video_id=clip.video_id,
        status=clip.status,
        filename=clip.filename,
        segments=clip.segments,
        error_message=clip.error_message,
    )


@router.get("/{clip_id}", response_model=ClipResponse)
async def get_clip(
    clip_id: int,
    current_user: UserDB = Depends(get_current_user),
    db = Depends(get_db),
):
    """Get clip status."""
    clip = db.query(ClipDB).filter(
        ClipDB.id == clip_id,
        ClipDB.user_id == current_user.id
    ).first()

    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")

    return ClipResponse(
        id=clip.id,
        video_id=clip.video_id,
        status=clip.status,
        filename=clip.filename,
        segments=clip.segments,
        error_message=clip.error_message,
    )


@router.get("/{clip_id}/download")
async def download_clip(
    clip_id: int,
    token: Optional[str] = None,
    db = Depends(get_db),
):
    """Download processed clip."""
    from fastapi.responses import FileResponse
    from urllib.parse import quote
    from app.core.auth import decode_access_token

    # Token-based auth (same pattern as video stream)
    if token:
        payload = decode_access_token(token)
        if payload is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        clip = db.query(ClipDB).filter(
            ClipDB.id == clip_id,
            ClipDB.user_id == int(user_id)
        ).first()
    else:
        # Fallback to header-based auth
        clip = db.query(ClipDB).filter(ClipDB.id == clip_id).first()

    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")

    if clip.status != ClipStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="Clip not ready for download")

    if not clip.filename:
        raise HTTPException(status_code=404, detail="Clip file not found")

    file_path = OUTPUT_DIR / clip.filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Clip file not found")

    return FileResponse(
        path=str(file_path),
        filename=f"clip_{clip_id}.mp4",
        media_type="video/mp4",
    )
