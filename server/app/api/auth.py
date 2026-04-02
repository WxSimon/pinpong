"""
Authentication API routes.
支持验证码验证、风控、存储配额等功能
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from typing import Optional
from sqlalchemy.orm import Session
from datetime import datetime
import logging

from app.core.auth import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)
from app.core.database import get_db
from app.core.models_db import UserDB, VerifyCodeDB
from app.core.verifiers import get_verifier, VerifyCodeType
from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()
security = HTTPBearer()


# Pydantic models
class SendCodeRequest(BaseModel):
    email: EmailStr
    code_type: str = "register"  # register | login | reset | bind


class UserRegister(BaseModel):
    email: EmailStr
    password: str
    nickname: Optional[str] = None
    verify_code: Optional[str] = None  # DEBUG模式下可选


class UserLogin(BaseModel):
    email: EmailStr
    password: str
    verify_code: Optional[str] = None  # 可选的验证码登录


class UserResponse(BaseModel):
    id: int
    email: str
    nickname: Optional[str]
    avatar: Optional[str]
    is_verified: bool
    storage_used: int
    storage_quota: int


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


def get_client_ip(request: Request) -> str:
    """获取客户端真实IP"""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def get_device_info(request: Request) -> str:
    """获取设备信息"""
    user_agent = request.headers.get("User-Agent", "")
    return user_agent[:500] if user_agent else ""


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> UserDB:
    """Get current user from JWT token."""
    token = credentials.credentials
    payload = decode_access_token(token)

    if payload is None:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(status_code=401, detail="Invalid token")

    user = db.query(UserDB).filter(UserDB.id == int(user_id)).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled")

    return user


@router.post("/send-code")
async def send_verify_code(
    data: SendCodeRequest,
    request: Request,
    db: Session = Depends(get_db)
):
    """发送验证码"""
    client_ip = get_client_ip(request)
    device_info = get_device_info(request)

    # 检查邮箱是否已注册（注册验证码时）
    if data.code_type == "register":
        existing = db.query(UserDB).filter(UserDB.email == data.email).first()
        if existing:
            raise HTTPException(status_code=400, detail="该邮箱已注册")

    # 获取验证器并发送验证码
    try:
        verifier = get_verifier(settings.VERIFIER_TYPE, {
            "smtp_host": settings.SMTP_HOST,
            "smtp_port": settings.SMTP_PORT,
            "smtp_user": settings.SMTP_USER,
            "smtp_password": settings.SMTP_PASSWORD,
            "from_email": settings.FROM_EMAIL,
            "from_name": settings.FROM_NAME,
            "code_length": settings.VERIFY_CODE_LENGTH,
            "expire_seconds": settings.VERIFY_EXPIRE_SECONDS,
            "rate_limit_per_ip": settings.RATE_LIMIT_PER_IP,
            "rate_limit_per_email": settings.RATE_LIMIT_PER_EMAIL,
        })

        code_type_map = {
            "register": VerifyCodeType.REGISTER,
            "login": VerifyCodeType.LOGIN,
            "reset": VerifyCodeType.RESET_PASSWORD,
            "bind": VerifyCodeType.BIND_ACCOUNT,
        }

        result = await verifier.send_code(
            target=data.email,
            code_type=code_type_map.get(data.code_type, VerifyCodeType.REGISTER),
            client_ip=client_ip,
            extra={"device_info": device_info}
        )

        if not result.success:
            raise HTTPException(status_code=400, detail=result.message)

        return {"message": "验证码已发送"}

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/register", response_model=TokenResponse)
async def register(
    user_data: UserRegister,
    request: Request,
    db: Session = Depends(get_db)
):
    """注册新用户（DEBUG模式下不需要验证码）"""
    client_ip = get_client_ip(request)
    device_info = get_device_info(request)

    # 验证验证码（DEBUG模式下跳过）
    from app.core.config import DEBUG
    if not DEBUG:
        try:
            verifier = get_verifier(settings.VERIFIER_TYPE, {
                "smtp_host": settings.SMTP_HOST,
                "smtp_port": settings.SMTP_PORT,
                "smtp_user": settings.SMTP_USER,
                "smtp_password": settings.SMTP_PASSWORD,
                "from_email": settings.FROM_EMAIL,
                "from_name": settings.FROM_NAME,
            })

            verify_result = await verifier.verify_code(
                target=user_data.email,
                code=user_data.verify_code,
                code_type=VerifyCodeType.REGISTER
            )

            if not verify_result.success:
                raise HTTPException(status_code=400, detail=verify_result.message)

        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    # 检查邮箱是否已存在
    existing_user = db.query(UserDB).filter(UserDB.email == user_data.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="该邮箱已注册")

    # 密码强度检查
    if len(user_data.password) < 6:
        raise HTTPException(status_code=400, detail="密码至少需要6位")

    # 创建用户
    hashed_password = hash_password(user_data.password)
    user = UserDB(
        email=user_data.email,
        hashed_password=hashed_password,
        nickname=user_data.nickname,
        register_ip=client_ip,
        register_device=device_info,
        register_source="web",
        register_time=datetime.utcnow(),
        is_verified=True,  # 验证码验证通过
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # 创建 token
    access_token = create_access_token(data={"sub": str(user.id)})

    logger.info(f"New user registered: {user.email} from IP: {client_ip}")

    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=user.id,
            email=user.email,
            nickname=user.nickname,
            avatar=user.avatar,
            is_verified=user.is_verified,
            storage_used=user.storage_used,
            storage_quota=user.storage_quota,
        )
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    user_data: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    """用户登录"""
    client_ip = get_client_ip(request)
    device_info = get_device_info(request)

    # 查找用户
    user = db.query(UserDB).filter(UserDB.email == user_data.email).first()

    if user is None:
        raise HTTPException(status_code=401, detail="邮箱或密码错误")

    # 验证密码
    if not verify_password(user_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="邮箱或密码错误")

    # 检查账号状态
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被禁用")

    # 更新登录信息
    user.last_login_ip = client_ip
    user.last_login_time = datetime.utcnow()
    user.login_count = (user.login_count or 0) + 1
    db.commit()

    # 创建 token
    access_token = create_access_token(data={"sub": str(user.id)})

    logger.info(f"User logged in: {user.email} from IP: {client_ip}")

    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=user.id,
            email=user.email,
            nickname=user.nickname,
            avatar=user.avatar,
            is_verified=user.is_verified,
            storage_used=user.storage_used,
            storage_quota=user.storage_quota,
        )
    )


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: UserDB = Depends(get_current_user)):
    """获取当前用户信息"""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        nickname=current_user.nickname,
        avatar=current_user.avatar,
        is_verified=current_user.is_verified,
        storage_used=current_user.storage_used,
        storage_quota=current_user.storage_quota,
    )
