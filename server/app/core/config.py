# Server configuration
import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"

# Ensure directories exist
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Server settings
SERVER_HOST = os.getenv("SERVER_HOST", "0.0.0.0")
SERVER_PORT = int(os.getenv("SERVER_PORT", "8000"))
DEBUG = os.getenv("DEBUG", "true").lower() == "true"

# CORS
CORS_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:3000",
]

# File upload
MAX_UPLOAD_SIZE = 500 * 1024 * 1024  # 500MB
ALLOWED_EXTENSIONS = {".mp4", ".mov", ".avi", ".webm", ".mkv"}

# JWT
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7 days

# ============================================
# 验证器配置
# ============================================
VERIFIER_TYPE = os.getenv("VERIFIER_TYPE", "email")  # email | wechat

# 邮箱验证器配置
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
FROM_EMAIL = os.getenv("FROM_EMAIL", SMTP_USER)
FROM_NAME = os.getenv("FROM_NAME", "剪拼")

VERIFY_CODE_LENGTH = int(os.getenv("VERIFY_CODE_LENGTH", "6"))
VERIFY_EXPIRE_SECONDS = int(os.getenv("VERIFY_EXPIRE_SECONDS", "300"))  # 5分钟

# 风控配置
RATE_LIMIT_PER_IP = int(os.getenv("RATE_LIMIT_PER_IP", "10"))  # 每IP每小时限制
RATE_LIMIT_PER_EMAIL = int(os.getenv("RATE_LIMIT_PER_EMAIL", "5"))  # 每邮箱每小时限制

# ============================================
# 存储配置
# ============================================
STORAGE_TYPE = os.getenv("STORAGE_TYPE", "local")  # local | oss | qiniu

# 本地存储配置
LOCAL_STORAGE_PATH = os.getenv("LOCAL_STORAGE_PATH", str(UPLOAD_DIR))
LOCAL_STORAGE_URL = os.getenv("LOCAL_STORAGE_URL", "/api/files")

# 阿里云OSS配置
OSS_ACCESS_KEY_ID = os.getenv("OSS_ACCESS_KEY_ID", "")
OSS_ACCESS_KEY_SECRET = os.getenv("OSS_ACCESS_KEY_SECRET", "")
OSS_ENDPOINT = os.getenv("OSS_ENDPOINT", "oss-cn-hangzhou.aliyuncs.com")
OSS_BUCKET_NAME = os.getenv("OSS_BUCKET_NAME", "")
OSS_BASE_URL = os.getenv("OSS_BASE_URL", "")

# 七牛云配置
QINIU_ACCESS_KEY = os.getenv("QINIU_ACCESS_KEY", "")
QINIU_SECRET_KEY = os.getenv("QINIU_SECRET_KEY", "")
QINIU_BUCKET = os.getenv("QINIU_BUCKET", "")
QINIU_DOMAIN = os.getenv("QINIU_DOMAIN", "")

# ============================================
# 视频优化配置
# ============================================
# 视频压缩配置
VIDEO_COMPRESS_ENABLED = os.getenv("VIDEO_COMPRESS_ENABLED", "true").lower() == "true"
VIDEO_COMPRESS_CRF = int(os.getenv("VIDEO_COMPRESS_CRF", "28"))  # 压缩质量 (18-28, 越小质量越好)
VIDEO_COMPRESS_PRESET = os.getenv("VIDEO_COMPRESS_PRESET", "medium")  # ultrafast/fast/medium/slow

# 视频转码配置（统一转成mp4/h264）
VIDEO_TRANSCODE_ENABLED = os.getenv("VIDEO_TRANSCODE_ENABLED", "true").lower() == "true"

# 缩略图配置
THUMBNAIL_ENABLED = os.getenv("THUMBNAIL_ENABLED", "true").lower() == "true"
THUMBNAIL_TIME = os.getenv("THUMBNAIL_TIME", "00:00:01")  # 截取第1秒
THUMBNAIL_WIDTH = int(os.getenv("THUMBNAIL_WIDTH", "320"))


class Settings:
    """Settings class for type hints."""
    UPLOAD_DIR: Path = UPLOAD_DIR
    OUTPUT_DIR: Path = OUTPUT_DIR
    MAX_UPLOAD_SIZE: int = MAX_UPLOAD_SIZE
    ALLOWED_EXTENSIONS: set = ALLOWED_EXTENSIONS
    SECRET_KEY: str = SECRET_KEY
    ALGORITHM: str = ALGORITHM
    ACCESS_TOKEN_EXPIRE_MINUTES: int = ACCESS_TOKEN_EXPIRE_MINUTES
    CORS_ORIGINS: list = CORS_ORIGINS

    # 验证器配置
    VERIFIER_TYPE: str = VERIFIER_TYPE
    SMTP_HOST: str = SMTP_HOST
    SMTP_PORT: int = SMTP_PORT
    SMTP_USER: str = SMTP_USER
    SMTP_PASSWORD: str = SMTP_PASSWORD
    FROM_EMAIL: str = FROM_EMAIL
    FROM_NAME: str = FROM_NAME
    VERIFY_CODE_LENGTH: int = VERIFY_CODE_LENGTH
    VERIFY_EXPIRE_SECONDS: int = VERIFY_EXPIRE_SECONDS
    RATE_LIMIT_PER_IP: int = RATE_LIMIT_PER_IP
    RATE_LIMIT_PER_EMAIL: int = RATE_LIMIT_PER_EMAIL

    # 存储配置
    STORAGE_TYPE: str = STORAGE_TYPE
    LOCAL_STORAGE_PATH: str = LOCAL_STORAGE_PATH
    LOCAL_STORAGE_URL: str = LOCAL_STORAGE_URL
    OSS_ACCESS_KEY_ID: str = OSS_ACCESS_KEY_ID
    OSS_ACCESS_KEY_SECRET: str = OSS_ACCESS_KEY_SECRET
    OSS_ENDPOINT: str = OSS_ENDPOINT
    OSS_BUCKET_NAME: str = OSS_BUCKET_NAME
    OSS_BASE_URL: str = OSS_BASE_URL
    QINIU_ACCESS_KEY: str = QINIU_ACCESS_KEY
    QINIU_SECRET_KEY: str = QINIU_SECRET_KEY
    QINIU_BUCKET: str = QINIU_BUCKET
    QINIU_DOMAIN: str = QINIU_DOMAIN

    # 视频优化配置
    VIDEO_COMPRESS_ENABLED: bool = VIDEO_COMPRESS_ENABLED
    VIDEO_COMPRESS_CRF: int = VIDEO_COMPRESS_CRF
    VIDEO_COMPRESS_PRESET: str = VIDEO_COMPRESS_PRESET
    VIDEO_TRANSCODE_ENABLED: bool = VIDEO_TRANSCODE_ENABLED
    THUMBNAIL_ENABLED: bool = THUMBNAIL_ENABLED
    THUMBNAIL_TIME: str = THUMBNAIL_TIME
    THUMBNAIL_WIDTH: int = THUMBNAIL_WIDTH


settings = Settings()
