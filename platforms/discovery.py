"""Platform spider auto-discovery"""

import importlib
import inspect
from pathlib import Path
from typing import Dict, Type

from core.base import BaseSpider


def discover_spiders() -> Dict[str, Type[BaseSpider]]:
    """自动发现所有平台爬虫

    扫描 platforms/ 目录下的所有 .py 文件，
    查找继承自 BaseSpider 的类。

    Returns:
        Dict[platform_name, spider_class]
    """
    spiders = {}
    platforms_dir = Path(__file__).parent

    for file_path in platforms_dir.glob("*.py"):
        # 跳过特殊文件
        if file_path.name.startswith(("_", "discovery")):
            continue

        module_name = f"platforms.{file_path.stem}"

        try:
            module = importlib.import_module(module_name)

            # 查找继承自 BaseSpider 的类
            for name, obj in inspect.getmembers(module):
                if (inspect.isclass(obj) and
                    issubclass(obj, BaseSpider) and
                    obj is not BaseSpider and
                    obj.name):  # 确保name已设置
                    spiders[obj.name] = obj

        except Exception as e:
            print(f"Warning: Failed to load {module_name}: {e}")

    return spiders


def get_spider_class(name: str) -> Type[BaseSpider]:
    """获取指定平台的爬虫类

    Args:
        name: 平台标识名，如 "weibo"

    Returns:
        Spider类

    Raises:
        ValueError: 如果平台不存在
    """
    spiders = discover_spiders()
    if name not in spiders:
        available = ", ".join(spiders.keys())
        raise ValueError(f"Unknown platform: {name}. Available: {available}")
    return spiders[name]


def list_platforms() -> Dict[str, str]:
    """列出所有可用平台

    Returns:
        Dict[name, display_name]
    """
    spiders = discover_spiders()
    return {
        name: cls.display_name or name
        for name, cls in spiders.items()
    }
