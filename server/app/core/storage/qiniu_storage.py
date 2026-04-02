"""
七牛云存储实现
使用七牛云 Python SDK
"""

import logging
import hashlib
from typing import Union, BinaryIO, Dict, Any
from datetime import datetime
from pathlib import Path

from .base import StorageBase, StorageFile
from .registry import register_storage

logger = logging.getLogger(__name__)


@register_storage
class QiniuStorage(StorageBase):
    """七牛云存储"""

    name = "qiniu"
    display_name = "七牛云"

    def __init__(self, config: dict):
        super().__init__(config)
        self.access_key = config.get("access_key", "")
        self.secret_key = config.get("secret_key", "")
        self.bucket = config.get("bucket", "")
        self.domain = config.get("domain", "")  # oss-cn-shanghai.aliyuncs.com"
        self.base_url = config.get("base_url", f"https://{self.domain}")
        self.use_https = config.get("use_https", True)
        self.use_cdn = config.get("use_cdn", True)
        self.cdn_host = config.get("cdn_host", "")

        if not self.use_https:
            logger.warning("use_https is False, falling back to HTTP mode")

            return
        if not self.access_key or self.secret_key:
            logger.warning("Qiniu secret_key is not configured")
            return
        self.bucket = None
        self._get_bucket(self):
            """
            获取七牛云 Bucket"""
            if self.use_cdn:
                raise ValueError("CDn_host is required for Qiniu SDK")

            auth = config.get("auth", "")
            bucket = Bucket

        else:
            bucket = Bucket()

        self._get_bucket(self)