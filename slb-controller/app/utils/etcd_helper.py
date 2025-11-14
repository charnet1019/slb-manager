"""etcd 辅助工具 - 提供共享的 etcd 操作功能"""
import json
import logging
from typing import Optional, Any, Dict
import etcd3

logger = logging.getLogger(__name__)


def get_json(etcd_client: etcd3.Etcd3Client, key: str, default: Optional[Any] = None) -> Optional[Any]:
    """
    从 etcd 获取 JSON 数据
    
    Args:
        etcd_client: etcd 客户端
        key: 键名
        default: 默认值（如果键不存在）
        
    Returns:
        解析后的 JSON 数据，如果不存在则返回 default
    """
    try:
        result = etcd_client.get(key)
        if result and result[0]:
            data = result[0].decode('utf-8')
            return json.loads(data)
        return default
    except json.JSONDecodeError as e:
        logger.error(f"Failed to decode JSON from etcd key {key}: {e}")
        return default
    except Exception as e:
        logger.error(f"Failed to get key {key} from etcd: {e}")
        return default


def put_json(etcd_client: etcd3.Etcd3Client, key: str, value: Any) -> bool:
    """
    将 JSON 数据存储到 etcd
    
    Args:
        etcd_client: etcd 客户端
        key: 键名
        value: 要存储的值（将被序列化为 JSON）
        
    Returns:
        成功返回 True，失败返回 False
    """
    try:
        json_data = json.dumps(value)
        etcd_client.put(key, json_data)
        return True
    except json.JSONEncodeError as e:
        logger.error(f"Failed to encode value to JSON for key {key}: {e}")
        return False
    except Exception as e:
        logger.error(f"Failed to put key {key} to etcd: {e}")
        return False


def get_all_with_prefix(etcd_client: etcd3.Etcd3Client, prefix: str, parse_json: bool = True) -> Dict[str, Any]:
    """
    获取指定前缀的所有键值对
    
    Args:
        etcd_client: etcd 客户端
        prefix: 键前缀
        parse_json: 是否解析 JSON（默认 True）
        
    Returns:
        键值对字典
    """
    results = {}
    try:
        for value, metadata in etcd_client.get_prefix(prefix):
            if value:
                key = metadata.key.decode('utf-8')
                if parse_json:
                    try:
                        results[key] = json.loads(value.decode('utf-8'))
                    except json.JSONDecodeError:
                        logger.warning(f"Failed to parse JSON for key {key}, storing raw value")
                        results[key] = value.decode('utf-8')
                else:
                    results[key] = value.decode('utf-8')
    except Exception as e:
        logger.error(f"Failed to get keys with prefix {prefix}: {e}")
    
    return results


def delete_with_prefix(etcd_client: etcd3.Etcd3Client, prefix: str) -> int:
    """
    删除指定前缀的所有键
    
    Args:
        etcd_client: etcd 客户端
        prefix: 键前缀
        
    Returns:
        删除的键数量
    """
    try:
        return etcd_client.delete_prefix(prefix)
    except Exception as e:
        logger.error(f"Failed to delete keys with prefix {prefix}: {e}")
        return 0
