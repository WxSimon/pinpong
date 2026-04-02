"""
存储提供者基类定义
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, Any, BinaryIO, Union
from datetime import datetime
from pathlib import Path


@dataclass
class StorageFile:
    """存储文件信息"""
    key: str                           # 文件唯一标识
    filename: str                    # 原始文件名
    size: int                         # 文件大小(字节)
    content_type: str                # MIME类型
    url: Optional[str] = None        # 访问URL
    metadata: Dict[str, Any] = None    # 元数据
    created_at: datetime = None       # 创建时间


class StorageBase(ABC):
    """存储提供者基类"""

    name: str = "base"
    display_name: str = "基础存储"

    def __init__(self, config: dict):
        """初始化存储提供者"""
        self.config = config

    @abstractmethod
    async def upload(
        self,
        file: Union[BinaryIO, bytes],
        filename: str,
        content_type: str = "application/octet-stream",
        metadata: Dict[str, Any] = None
    ) -> StorageFile:
        """
        上传文件

        Args:
            file: 文件内容(二进制)
            filename: 原始文件名
            content_type: MIME类型
            metadata: 额外元数据

        Returns:
            StorageFile: 上传后的文件信息
        """
        pass

    @abstractmethod
    async def download(self, key: str) -> BinaryIO:
        """
        下载文件

        Args:
            key: 文件唯一标识

        Returns:
            BinaryIO: 文件内容
        """
        pass

    @abstractmethod
    async def delete(self, key: str) -> bool:
        """
        删除文件

        Args:
            key: 文件唯一标识

        Returns:
            bool: 是否删除成功
        """
        pass

    @abstractmethod
    async def get_url(self, key: str, expires: int = 3600) -> str:
        """
        获取文件访问URL

        Args:
            key: 文件唯一标识
            expires: URL有效期(秒)

        Returns:
            str: 访问URL
        """
        pass

    @abstractmethod
    async def exists(self, key: str) -> bool:
        """
        检查文件是否存在

        Args:
            key: 文件唯一标识

        Returns:
            bool: 文件是否存在
        """
        pass

    @abstractmethod
    async def get_info(self, key: str) -> Optional[StorageFile]:
        """
        获取文件信息

        Args:
            key: 文件唯一标识

        Returns:
            Optional[StorageFile]: 文件信息，不存在则返回None
        """
        pass

    @abstractmethod
    async def list_files(self, prefix: str = "") -> list[StorageFile]:
        """
        列出文件

        Args:
            prefix: 文件前缀

        Returns:
            list[StorageFile]: 文件列表
        """
        pass
