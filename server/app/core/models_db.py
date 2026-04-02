"""
SQLAlchemy ORM models for database persistence.
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import json

Base = declarative_base()


class UserDB(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    nickname = Column(String(100), nullable=True)
    avatar = Column(String(500), nullable=True)

    # 注册风控信息
    register_ip = Column(String(50), nullable=True)
    register_device = Column(String(500), nullable=True)  # User-Agent
    register_source = Column(String(50), nullable=True)   # web/app/api
    register_time = Column(DateTime, default=datetime.utcnow)

    # 登录信息
    last_login_ip = Column(String(50), nullable=True)
    last_login_time = Column(DateTime, nullable=True)
    login_count = Column(Integer, default=0)

    # 账号状态
    is_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)

    # 风控分数 (0-1, 越高越危险)
    risk_score = Column(Float, default=0.0)

    # 存储配额
    storage_used = Column(Integer, default=0)  # 已用存储空间(字节)
    storage_quota = Column(Integer, default=10 * 1024 * 1024 * 1024)  # 默认10GB配额

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class VerifyCodeDB(Base):
    """验证码记录表"""
    __tablename__ = "verify_codes"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    target = Column(String(255), nullable=False, index=True)  # 邮箱/手机号
    code = Column(String(10), nullable=False)
    code_type = Column(String(20), nullable=False)  # register/login/reset/bind

    # 风控信息
    client_ip = Column(String(50), nullable=True)
    device_info = Column(String(500), nullable=True)

    # 状态
    is_used = Column(Boolean, default=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class VideoDB(Base):
    __tablename__ = "videos"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    original_name = Column(String(500), nullable=False)
    file_path = Column(String(1000), nullable=False)
    storage_key = Column(String(500), nullable=True)  # 云存储key
    storage_type = Column(String(20), default="local")  # local/oss/qiniu

    size = Column(Integer, nullable=False)
    compressed_size = Column(Integer, nullable=True)  # 压缩后大小
    duration = Column(Float, nullable=True)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)

    # 缩略图
    thumbnail_path = Column(String(500), nullable=True)
    thumbnail_storage_key = Column(String(500), nullable=True)

    # 处理状态
    status = Column(String(20), default="uploaded")  # uploaded/processing/ready/failed
    is_compressed = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)


class ClipDB(Base):
    __tablename__ = "clips"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    video_id = Column(Integer, ForeignKey("videos.id"), nullable=False, index=True)
    filename = Column(String(255), nullable=True)
    file_path = Column(String(1000), nullable=True)
    storage_key = Column(String(500), nullable=True)
    storage_type = Column(String(20), default="local")

    status = Column(String(50), default="pending")
    error_message = Column(String(1000), nullable=True)
    segments_json = Column(Text, nullable=False, default="[]")

    created_at = Column(DateTime, default=datetime.utcnow)

    @property
    def segments(self):
        try:
            return json.loads(self.segments_json or "[]")
        except:
            return []

    @segments.setter
    def segments(self, value):
        self.segments_json = json.dumps(value) if value else "[]"


class ClipStatus:
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VideoStatus:
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
