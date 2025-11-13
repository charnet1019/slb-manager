import pytest
from unittest.mock import Mock, patch, MagicMock
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.config_watcher import ConfigWatcher

class TestConfigWatcher(unittest.TestCase):
    
    def setUp(self):
        """测试前准备"""
        self.watcher = ConfigWatcher()
    
    @patch('app.services.config_watcher.etcd3')
    def test_connect_etcd_success(self, mock_etcd3):
        """测试成功连接etcd"""
        # 模拟etcd客户端和状态检查
        mock_client = Mock()
        mock_etcd3.client.return_value = mock_client
        mock_client.status.return_value = True
        
        # 执行测试
        result = self.watcher.connect_etcd()
        
        # 验证结果
        self.assertTrue(result)
        mock_etcd3.client.assert_called_once_with(
            host=self.watcher.etcd_client.host,
            port=self.watcher.etcd_client.port
        )
        mock_client.status.assert_called_once()
    
    @patch('app.services.config_watcher.etcd3')
    def test_connect_etcd_failure(self, mock_etcd3):
        """测试连接etcd失败"""
        from app.core.exceptions import EtcdConnectionError
        
        # 模拟连接失败
        mock_etcd3.client.side_effect = Exception("Connection failed")
        
        # 验证抛出异常
        with self.assertRaises(EtcdConnectionError):
            self.watcher.connect_etcd()
    
    @patch('app.services.config_watcher.etcd3')
    def test_watch_config_changes_without_client(self, mock_etcd3):
        """测试在没有连接etcd的情况下监听配置变更"""
        from app.core.exceptions import EtcdConnectionError
        
        # 确保etcd_client为None
        self.watcher.etcd_client = None
        
        # 验证抛出异常
        with self.assertRaises(EtcdConnectionError):
            self.watcher.watch_config_changes()

if __name__ == '__main__':
    unittest.main()
