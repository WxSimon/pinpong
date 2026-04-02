"""
验证器基类定义
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Any
from enum import Enum


class VerifyCodeType(str, Enum):
    """验证码类型"""
    REGISTER = "register"      # 注册验证码
    LOGIN = "login"           # 登录验证码
    RESET_PASSWORD = "reset"   # 重置密码验证码
    BIND_ACCOUNT = "bind"      # 绑定账号验证码


@dataclass
class VerifyCodeData:
    """验证码数据"""
    code: str                          # 验证码
    target: str                        # 目标（邮箱/手机号等）
    code_type: VerifyCodeType          # 验证码类型
    expires_at: float                  # 过期时间戳
    created_at: float                  # 创建时间戳
    extra: Dict[str, Any] = None       # 额外信息（如IP、设备信息等）

    def __post_init__(self):
        if self.extra is None:
            self.extra = {}


@dataclass
class VerifyResult:
    """验证结果"""
    success: bool
    message: str
    error_code: Optional[str] = None
    extra: Dict[str, Any] = None

    def __post_init__(self):
        if self.extra is None:
            self.extra = {}


class VerifierBase(ABC):
    """
    验证器基类
    所有验证器必须实现这些方法
    """

    def __init__(self, config: dict = None):
        """初始化验证器，子类可覆盖以接收配置"""
        self.config = config or {}

    @property
    @abstractmethod
    def name(self) -> str:
        """验证器名称，如 'email', 'wechat' """
        pass

    @property
    @abstractmethod
    def display_name(self) -> str:
        """验证器显示名称，如 '邮箱验证', '微信验证' """
        pass

    @abstractmethod
    async def send_code(
        self,
        target: str,
        code_type: VerifyCodeType,
        client_ip: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None
    ) -> VerifyResult:
        """
        发送验证码

        Args:
            target: 验证目标（邮箱地址/手机号等）
            code_type: 验证码类型
            client_ip: 客户端IP（用于风控）
            extra: 额外参数

        Returns:
            VerifyResult: 发送结果
        """
        pass

    @abstractmethod
    async def verify_code(
        self,
        target: str,
        code: str,
        code_type: VerifyCodeType,
        consume: bool = True
    ) -> VerifyResult:
        """
        验证验证码

        Args:
            target: 验证目标
            code: 用户输入的验证码
            code_type: 验证码类型
            consume: 是否消费验证码（验证后删除）

        Returns:
            VerifyResult: 验证结果
        """
        pass

    async def is_available(self) -> bool:
        """
        检查验证器是否可用
        例如检查邮件服务器是否配置、微信服务是否可用等
        """
        return True

    def get_rate_limit_key(self, target: str, code_type: VerifyCodeType, client_ip: str) -> str:
        """
        获取限流key
        用于防止刷验证码
        """
        return f"verify:{self.name}:{code_type.value}:{target}:{client_ip}"
