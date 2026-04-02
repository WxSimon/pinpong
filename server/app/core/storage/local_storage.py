"""
本地存储实现
"""

import aiofiles
import logging
from pathlib import Path
from typing import Union, BinaryIO, Dict, Any
from datetime import datetime

from .base import StorageBase, StorageFile
from .registry import register_storage

import uuid

logger = logging.getLogger(__name__)


@register_storage
class LocalStorage(StorageBase):
    """本地文件存储"""

    name = "local"
    display_name = "本地存储"

    def __init__(self, config: dict):
        super().__init__(config)
        self.base_path = Path(config.get("base_path", "./uploads"))
        self.base_url = config.get("base_url", "/api/files")
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _get_file_path(self, key: str) -> Path:
        """获取文件物理路径"""
        return self.base_path / key

    def _guess_content_type(self, file_path: Path) -> str:
        """猜测文件MIME类型"""
        suffix_map = {
            '.mp4': 'video/mp4',
            '.mov': 'video/quicktime',
            '.avi': 'video/x-msvideo',
            '.webm': 'video/webm',
            '.mkv': 'video/x-matroska',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
        }
        return suffix_map.get(file_path.suffix.lower(), 'application/octet-stream')

    async def upload(
        self,
        file: Union[BinaryIO, bytes],
        filename: str,
        content_type: str = "application/octet-stream",
        metadata: Dict[str, Any] = None
    ) -> StorageFile:
        """上传文件到本地"""
        # 生成唯一key
        ext = Path(filename).suffix
        key = f"{uuid.uuid4()}{ext}"
        file_path = self._get_file_path(key)

        # 确保目录存在
        file_path.parent.mkdir(parents=True, exist_ok=True)

        # 写入文件
        if isinstance(file, bytes):
            async with aiofiles.open(file_path, 'wb') as f:
                await f.write(file)
            size = len(file)
        else:
            # 文件对象
            async with aiofiles.open(file_path, 'wb') as f:
                content = file.read()
                await f.write(content)
                size = len(content)

        return StorageFile(
            key=key,
            filename=filename,
            size=size,
            content_type=content_type,
            url=f"{self.base_url}/{key}",
            metadata=metadata,
            created_at=datetime.now()
        )

    async def download(self, key: str) -> BinaryIO:
        """下载文件"""
        file_path = self._get_file_path(key)
        if not file_path.exists():
                raise FileNotFoundError(f"File not found: {key}")

        async with aiofiles.open(file_path, 'rb') as f:
            content = await f.read()

        # 返回BytesIO对象
        from io import BytesIO
        return BytesIO(content)

    async def delete(self, key: str) -> bool:
        """删除文件"""
        file_path = self._get_file_path(key)
        if not file_path.exists():
                return False

        try:
            await aiofiles.os.remove(file_path)
            return True
        except Exception as e:
            logger.error(f"Failed to delete file {key}: {e}")
            return False

    async def get_url(self, key: str, expires: int = 3600) -> str:
        """获取文件访问URL（本地存储忽略expires）"""
        return f"{self.base_url}/{key}"

    async def exists(self, key: str) -> bool:
        """检查文件是否存在"""
        file_path = self._get_file_path(key)
        return file_path.exists()

    async def get_info(self, key: str) -> Optional[StorageFile]:
        """获取文件信息"""
        file_path = self._get_file_path(key)
        if not file_path.exists():
            return None

        stat = file_path.stat()
        return StorageFile(
            key=key,
            filename=file_path.name,
            size=stat.st_size,
            content_type=self._guess_content_type(file_path),
            url=f"{self.base_url}/{key}",
            created_at=datetime.fromtimestamp(stat.st_ctime)
        )

    async def list_files(self, prefix: str = "") -> list[StorageFile]:
        """列出文件"""
        files = []
        search_path = self.base_path / prefix if prefix else self.base_path

        if not search_path.exists():
            return files

        for file_path in search_path.rglob("*"):
            if file_path.is_file():
                rel_path = file_path.relative_to(self.base_path)
                stat = file_path.stat()
                files.append(StorageFile(
                    key=str(rel_path),
                    filename=file_path.name,
                    size=stat.st_size,
                    content_type=self._guess_content_type(file_path),
                    url=f"{self.base_url}/{rel_path}",
                    created_at=datetime.fromtimestamp(stat.st_ctime)
                ))

        return files
