"""
验证器注册表
"""

from typing import Dict, Type, List
from .base import VerifierBase
import logging

logger = logging.getLogger(__name__)

# 验证器注册表
_VERIFIERS: Dict[str, Type[VerifierBase]] = {}


def register_verifier(verifier_class: Type[VerifierBase]) -> Type[VerifierBase]:
    """
    注册验证器（装饰器用法）

    Usage:
        @register_verifier
        class EmailVerifier(VerifierBase):
            ...
    """
    instance = verifier_class()
    _VERIFIERS[instance.name] = verifier_class
    return verifier_class


def get_verifier(name: str, config: dict = None) -> VerifierBase:
    """
    获取验证器实例

    Args:
        name: 验证器名称，如 'email', 'wechat'
        config: 配置字典

    Returns:
        VerifierBase: 验证器实例

    Raises:
        ValueError: 验证器不存在
    """
    if name not in _VERIFIERS:
        raise ValueError(f"Unknown verifier: {name}. Available: {list(_VERIFIERS.keys())}")

    verifier_class = _VERIFIERS[name]
    return verifier_class(config or {})


def list_verifiers() -> List[Dict[str, str]]:
    """
    列出所有可用的验证器

    Returns:
        List[Dict]: [{"name": "email", "display_name": "邮箱验证"}, ...]
    """
    return [
        {"name": name, "display_name": cls.display_name}
        for name, cls in _VERIFIERS.items()
    ]
