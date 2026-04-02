"""
存储插件模块
支持多种存储后端：本地存储、阿里云OSS、 七牛云等
"""

from .base import StorageBase, StorageFile
from .local_storage import LocalStorage
from .registry import get_storage, register_storage, list_storages

__all__ = [
    'StorageBase',
    'StorageFile',
    'LocalStorage',
    'get_storage',
    'register_storage',
    'list_storages',
]
