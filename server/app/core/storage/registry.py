"""
存储提供者注册表
"""

from typing import Dict, Type, List
from .base import StorageBase
import logging

logger = logging.getLogger(__name__)

# 存储提供者注册表
_STORAGES: Dict[str, Type[StorageBase]] = {}


def register_storage(storage_class: Type[StorageBase]) -> Type[StorageBase]:
    """
    注册存储提供者（装饰器用法）

    Usage:
        @register_storage
        class LocalStorage(StorageBase):
            ...
    """
    instance = storage_class()
    _STORAGES[instance.name] = storage_class
    return storage_class


def get_storage(name: str, config: dict = None) -> StorageBase:
    """
    获取存储提供者实例

    Args:
        name: 存储提供者名称，如 'local', 'aliyun', 'qiniu'
        config: 配置字典

    Returns:
        StorageBase: 存储提供者实例

    Raises:
        ValueError: 存储提供者不存在
    """
    if name not in _STORAGES:
        raise ValueError(f"Unknown storage: {name}. Available: {list(_STORAGES.keys())}")

    storage_class = _STORAGES[name]
    return storage_class(config or {})


def list_storages() -> List[Dict[str, str]]:
    """
    列出所有可用的存储提供者

    Returns:
        List[Dict]: [{"name": "local", "display_name": "本地存储"}, ...]
    """
    return [
        {"name": name, "display_name": cls.display_name}
        for name, cls in _STORAGES.items()
    ]
