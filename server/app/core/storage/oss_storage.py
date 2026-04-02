"""
阿里云 OSS 存储实现
"""

import logging
import uuid
from pathlib import Path
from typing import BinaryIO, Union, Optional, Dict, Any
from datetime import datetime
from io import BytesIO

from .base import StorageBase, StorageFile
from .registry import register_storage

logger = logging.getLogger(__name__)


@register_storage
class OSSStorage(StorageBase):
    """阿里云 OSS 存储"""

    name = "oss"
    display_name = "阿里云OSS"

    def __init__(self, config: dict):
        super().__init__(config)
        self.access_key_id = config.get("access_key_id", "")
        self.access_key_secret = config.get("access_key_secret", "")
        self.endpoint = config.get("endpoint", "oss-cn-hangzhou.aliyuncs.com")
        self.bucket_name = config.get("bucket_name", "")
        self.base_url = config.get("base_url", "")
        self._bucket = None

    def _get_bucket(self):
        """获取 OSS Bucket 对象（懒加载）"""
        if self._bucket is None:
            try:
                import oss2
                auth = oss2.Auth(self.access_key_id, self.access_key_secret)
                self._bucket = oss2.Bucket(auth, self.endpoint, self.bucket_name)
            except ImportError:
                raise RuntimeError("请安装 oss2: pip install oss2")
        return self._bucket

    async def upload(
        self,
        file: Union[BinaryIO, bytes],
        filename: str,
        content_type: str = "application/octet-stream",
        metadata: Dict[str, Any] = None
    ) -> StorageFile:
        """上传文件到 OSS"""
        bucket = self._get_bucket()

        # 生成唯一key（按日期分目录）
        ext = Path(filename).suffix
        date_prefix = datetime.now().strftime("%Y/%m/%d")
        key = f"{date_prefix}/{uuid.uuid4()}{ext}"

        # 获取文件内容
        if isinstance(file, bytes):
            content = file
        else:
            content = file.read()

        size = len(content)

        # 上传
        bucket.put_object(key, content, headers={'Content-Type': content_type})

        url = f"{self.base_url}/{key}" if self.base_url else f"https://{self.bucket_name}.{self.endpoint}/{key}"

        return StorageFile(
            key=key,
            filename=filename,
            size=size,
            content_type=content_type,
            url=url,
            metadata=metadata,
            created_at=datetime.now()
        )

    async def download(self, key: str) -> BinaryIO:
        """从 OSS 下载文件"""
        bucket = self._get_bucket()
        try:
            result = bucket.get_object(key)
            return BytesIO(result.read())
        except Exception as e:
            raise FileNotFoundError(f"File not found: {key}") from e

    async def delete(self, key: str) -> bool:
        """从 OSS 删除文件"""
        bucket = self._get_bucket()
        try:
            bucket.delete_object(key)
            return True
        except Exception as e:
            logger.error(f"Failed to delete file {key}: {e}")
            return False

    async def get_url(self, key: str, expires: int = 3600) -> str:
        """获取 OSS 签名URL"""
        bucket = self._get_bucket()
        return bucket.sign_url('GET', key, expires)

    async def exists(self, key: str) -> bool:
        """检查文件是否存在"""
        bucket = self._get_bucket()
        return bucket.object_exists(key)

    async def get_info(self, key: str) -> Optional[StorageFile]:
        """获取文件信息"""
        bucket = self._get_bucket()
        try:
            meta = bucket.head_object(key)
            return StorageFile(
                key=key,
                filename=Path(key).name,
                size=meta.content_length,
                content_type=meta.headers.get('Content-Type', 'application/octet-stream'),
                url=f"{self.base_url}/{key}" if self.base_url else f"https://{self.bucket_name}.{self.endpoint}/{key}",
                created_at=datetime.now()
            )
        except Exception:
            return None

    async def list_files(self, prefix: str = "") -> list[StorageFile]:
        """列出 OSS 文件"""
        bucket = self._get_bucket()
        files = []

        for obj in oss2.ObjectIterator(bucket, prefix=prefix):
            if obj.key.endswith('/'):
                continue
            files.append(StorageFile(
                key=obj.key,
                filename=Path(obj.key).name,
                size=obj.size,
                content_type="application/octet-stream",
                url=f"{self.base_url}/{obj.key}" if self.base_url else f"https://{self.bucket_name}.{self.endpoint}/{obj.key}",
                created_at=datetime.now()
            ))

        return files
