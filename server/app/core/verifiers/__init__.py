"""
验证器插件模块
支持多种验证方式：邮箱验证码、微信验证等
"""

from .base import VerifierBase, VerifyCodeData, VerifyResult, VerifyCodeType
from .email_verifier import EmailVerifier
from .registry import get_verifier, register_verifier, list_verifiers

__all__ = [
    'VerifierBase',
    'VerifyCodeData',
    'VerifyResult',
    'VerifyCodeType',
    'EmailVerifier',
    'get_verifier',
    'register_verifier',
    'list_verifiers',
]
