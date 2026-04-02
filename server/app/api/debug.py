"""
Debug API routes for model testing.
Only available in DEBUG mode.
"""

from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel
from typing import List, Optional
import os
import uuid
import base64
import cv2
import numpy as np
from pathlib import Path

from app.core.config import settings, DEBUG
from app.core.detectors.yolo_detector import YOLODetector

router = APIRouter()


class DetectionResult(BaseModel):
    """Single image detection result."""
    filename: str
    detections: List[dict]
    annotated_image: Optional[str] = None  # base64 encoded image
    error: Optional[str] = None


class BatchDetectionResponse(BaseModel):
    """Batch detection response."""
    results: List[DetectionResult]
    model_info: dict
    total_detections: int


def detect_in_image(image_data: bytes, filename: str, confidence: float = 0.3) -> DetectionResult:
    """Detect ping pong balls in a single image."""
    try:
        # Decode image
        nparr = np.frombuffer(image_data, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if image is None:
            return DetectionResult(
                filename=filename,
                detections=[],
                error="Failed to decode image"
            )

        # Initialize detector with custom model
        model_path = Path(__file__).parent.parent.parent / "best.pt"
        if not model_path.exists():
            return DetectionResult(
                filename=filename,
                detections=[],
                error=f"Model file not found: {model_path}"
            )

        detector = YOLODetector(
            model_path=str(model_path),
            confidence=confidence,
        )

        # Run detection
        positions = detector.detect(image)

        # Convert to dict format
        detections = [
            {
                "x": float(p.x),
                "y": float(p.y),
                "radius": float(p.radius),
                "confidence": float(p.confidence),
            }
            for p in positions
        ]

        # Draw detections on image
        for pos in positions:
            center = (int(pos.x), int(pos.y))
            radius = int(pos.radius)
            # Draw circle
            cv2.circle(image, center, radius, (0, 255, 0), 2)
            # Draw center point
            cv2.circle(image, center, 3, (0, 0, 255), -1)
            # Draw confidence
            cv2.putText(
                image,
                f"{pos.confidence:.2f}",
                (int(pos.x) - 20, int(pos.y) - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 255, 0),
                1,
            )

        # Encode annotated image to base64
        _, buffer = cv2.imencode('.jpg', image, [cv2.IMWRITE_JPEG_QUALITY, 85])
        annotated_base64 = base64.b64encode(buffer).decode('utf-8')

        return DetectionResult(
            filename=filename,
            detections=detections,
            annotated_image=annotated_base64,
        )
    except Exception as e:
        return DetectionResult(
            filename=filename,
            detections=[],
            error=str(e)
        )


@router.post("/detect-images", response_model=BatchDetectionResponse)
async def detect_images(
    files: List[UploadFile] = File(...),
    confidence: float = Form(0.3),
):
    """
    Batch detect ping pong balls in uploaded images.
    Only available in DEBUG mode.
    """
    if not DEBUG:
        raise HTTPException(
            status_code=404,
            detail="Debug endpoints are disabled in production mode"
        )

    # Check model exists
    model_path = Path(__file__).parent.parent.parent / "best.pt"

    results = []
    total_detections = 0

    for file in files:
        # Read file content
        content = await file.read()

        # Run detection in thread pool
        result = await run_in_threadpool(
            detect_in_image,
            content,
            file.filename,
            confidence
        )

        results.append(result)
        total_detections += len(result.detections)

    return BatchDetectionResponse(
        results=results,
        model_info={
            "model_path": str(model_path),
            "model_exists": model_path.exists(),
            "confidence_threshold": confidence,
        },
        total_detections=total_detections,
    )


@router.get("/status")
async def debug_status():
    """Check if debug mode is enabled."""
    return {
        "debug": DEBUG,
        "model_exists": (Path(__file__).parent.parent.parent / "best.pt").exists(),
    }
