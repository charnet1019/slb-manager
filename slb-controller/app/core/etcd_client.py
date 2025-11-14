"""etcd 客户端单例模块"""
import etcd3
import logging
import threading
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)

class EtcdClientSingleton:
    """etcd 客户端单例类 - 使用双重检查锁模式"""
    
    _instance: Optional[etcd3.Etcd3Client] = None
    _lock = threading.Lock()
    
    @classmethod
    def get_client(cls) -> etcd3.Etcd3Client:
        """
        获取 etcd 客户端单例
        
        使用双重检查锁模式确保线程安全且性能最优：
        1. 第一次检查避免不必要的锁获取
        2. 锁保证线程安全
        3. 第二次检查避免重复创建
        
        Returns:
            etcd3.Etcd3Client: etcd 客户端实例
        """
        # 第一次检查（无锁）- 快速路径
        if cls._instance is not None:
            return cls._instance
        
        # 获取锁
        with cls._lock:
            # 第二次检查（有锁）- 防止重复创建
            if cls._instance is None:
                logger.info(f"Creating new etcd client connection to {settings.ETCD_HOST}:{settings.ETCD_PORT}")
                try:
                    cls._instance = etcd3.client(
                        host=settings.ETCD_HOST,
                        port=settings.ETCD_PORT
                    )
                    # 测试连接
                    cls._instance.status()
                    logger.info("Etcd client connection established successfully")
                except Exception as e:
                    logger.error(f"Failed to create etcd client: {e}")
                    raise
            
            return cls._instance
    
    @classmethod
    def close(cls):
        """关闭 etcd 客户端连接"""
        with cls._lock:
            if cls._instance is not None:
                try:
                    logger.info("Closing etcd client connection")
                    cls._instance.close()
                    cls._instance = None
                    logger.info("Etcd client connection closed")
                except Exception as e:
                    logger.error(f"Error closing etcd client: {e}")


def get_etcd_client() -> etcd3.Etcd3Client:
    """
    依赖注入函数 - 用于 FastAPI 的 Depends
    
    Returns:
        etcd3.Etcd3Client: etcd 客户端实例
    """
    return EtcdClientSingleton.get_client()
