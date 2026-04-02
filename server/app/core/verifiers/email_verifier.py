"""
邮箱验证码发送器
使用 SMTP 发送验证码邮件
"""

import asyncio
import logging
import random
import string
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict, Any
from datetime import datetime

from .base import VerifierBase, VerifyCodeType, VerifyCodeData, VerifyResult
from .registry import register_verifier

logger = logging.getLogger(__name__)


@register_verifier
class EmailVerifier(VerifierBase):
    """邮箱验证码发送器"""

    name = "email"
    display_name = "邮箱验证"

    def __init__(self, config: dict = None):
        super().__init__(config)
        config = config or {}
        self.smtp_host = config.get("smtp_host", "smtp.gmail.com")
        self.smtp_port = config.get("smtp_port", 587)
        self.smtp_user = config.get("smtp_user", "")
        self.smtp_password = config.get("smtp_password", "")
        self.from_email = config.get("from_email", self.smtp_user)
        self.from_name = config.get("from_name", "剪拼")
        self.code_length = config.get("code_length", 6)
        self.expire_seconds = config.get("expire_seconds", 300)  # 5分钟
        self.rate_limit_per_ip = config.get("rate_limit_per_ip", 10)  # 每IP每小时限制
        self.rate_limit_per_email = config.get("rate_limit_per_email", 5)  # 每邮箱每小时限制

        # 内存存储（生产环境应使用 Redis）
        self._codes: Dict[str, VerifyCodeData] = {}
        self._ip_rate_limit: Dict[str, list] = {}  # IP -> timestamps
        self._email_rate_limit: Dict[str, list] = {}  # email -> timestamps

    async def send_code(
        self,
        target: str,
        code_type: VerifyCodeType,
        client_ip: str = "",
        extra: Dict[str, Any] = None
    ) -> VerifyResult:
        """发送邮箱验证码"""
        # 风控检查
        if not self._check_rate_limit(target, client_ip):
            return VerifyResult(
                success=False,
                message="发送过于频繁，请稍后再试"
            )

        # 生成验证码
        code = self._generate_code()

        # 存储验证码
        code_data = VerifyCodeData(
            code=code,
            target=target,
            code_type=code_type,
            expires_at=datetime.now().timestamp() + self.expire_seconds,
            created_at=datetime.now().timestamp(),
            extra={"client_ip": client_ip, **(extra or {})}
        )
        self._codes[f"{target}:{code_type.value}"] = code_data

        # 发送邮件
        try:
            await self._send_email(target, code, code_type)
            logger.info(f"Sent verify code to {target}")
            return VerifyResult(
                success=True,
                message="验证码已发送"
            )
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return VerifyResult(
                success=False,
                message=f"发送失败: {str(e)}"
            )

    async def verify_code(
        self,
        target: str,
        code: str,
        code_type: VerifyCodeType,
        consume: bool = True
    ) -> VerifyResult:
        """验证验证码"""
        key = f"{target}:{code_type.value}"
        code_data = self._codes.get(key)

        if not code_data:
            return VerifyResult(success=False, message="验证码不存在或已过期")

        if datetime.now().timestamp() > code_data.expires_at:
            if consume:
                del self._codes[key]
            return VerifyResult(success=False, message="验证码已过期")

        if code_data.code != code:
            return VerifyResult(success=False, message="验证码错误")

        # 验证成功，删除验证码
        if consume:
            del self._codes[key]

        return VerifyResult(success=True, message="验证成功")

    def _generate_code(self) -> str:
        """生成数字验证码"""
        return ''.join(random.choices(string.digits, k=self.code_length))

    def _check_rate_limit(self, email: str, client_ip: str) -> bool:
        """检查发送频率限制"""
        now = datetime.now().timestamp()
        hour_ago = now - 3600

        # 清理过期记录
        self._ip_rate_limit[client_ip] = [
            t for t in self._ip_rate_limit.get(client_ip, [])
            if t > hour_ago
        ]
        self._email_rate_limit[email] = [
            t for t in self._email_rate_limit.get(email, [])
            if t > hour_ago
        ]

        # 检查限制
        if len(self._ip_rate_limit.get(client_ip, [])) >= self.rate_limit_per_ip:
            return False
        if len(self._email_rate_limit.get(email, [])) >= self.rate_limit_per_email:
            return False

        # 记录本次发送
        self._ip_rate_limit.setdefault(client_ip, []).append(now)
        self._email_rate_limit.setdefault(email, []).append(now)

        return True

    async def _send_email(self, to_email: str, code: str, code_type: VerifyCodeType):
        """发送邮件"""
        # 获取邮件模板
        subject, body = self._get_email_template(code, code_type)

        # 构建邮件
        msg = MIMEMultipart()
        msg['From'] = f"{self.from_name} <{self.from_email}>"
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'html', 'utf-8'))

        # 发送邮件
        def send_sync():
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)

        # 在线程池中执行同步发送
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, send_sync)

    def _get_email_template(self, code: str, code_type: VerifyCodeType) -> tuple:
        """获取邮件模板"""
        type_names = {
            VerifyCodeType.REGISTER: "注册账号",
            VerifyCodeType.LOGIN: "登录验证",
            VerifyCodeType.RESET_PASSWORD: "重置密码",
            VerifyCodeType.BIND_ACCOUNT: "绑定账号",
        }
        type_name = type_names.get(code_type, "验证")

        subject = f"【剪拼】您的{type_name}验证码"

        body = f"""
        <!DOCTYPE html>
        <html>
        <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; padding: 20px;">
            <div style="max-width: 480px; margin: 0 auto; background: #f9fafb; padding: 32px; border-radius: 12px;">
                <h2 style="color: #1a1a1a; margin: 0 0 24px;">{type_name}验证码</h2>
                <div style="background: #fff; padding: 24px; border-radius: 8px; text-align: center; margin-bottom: 24px;">
                    <span style="font-size: 32px; font-weight: bold; letter-spacing: 8px; color: #2563eb;">{code}</span>
                </div>
                <p style="color: #666; font-size: 14px; margin: 0;">
                    验证码将在 <strong>5分钟</strong> 内失效，请尽快完成验证。<br>
                    如果这不是您的操作，请忽略此邮件。
                </p>
                <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 24px 0;">
                <p style="color: #999; font-size: 12px; margin: 0;">
                    此邮件由系统自动发送，请勿回复
                </p>
            </div>
        </body>
        </html>
        """

        return subject, body
