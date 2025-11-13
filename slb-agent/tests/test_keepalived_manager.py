import unittest
from unittest.mock import Mock, patch, mock_open
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.utils.keepalived_manager import KeepalivedManager

class TestKeepalivedManager(unittest.TestCase):
    
    def setUp(self):
        """测试前准备"""
        self.manager = KeepalivedManager()
    
    @patch('app.utils.keepalived_manager.os.path.exists')
    @patch('app.utils.keepalived_manager.os.makedirs')
    @patch('builtins.open', new_callable=mock_open)
    def test_write_config_success(self, mock_file, mock_makedirs, mock_exists):
        """测试成功写入配置"""
        # 模拟目录不存在
        mock_exists.return_value = False
        
        # 测试数据
        config_content = "virtual_server 192.168.1.100 80 { }"
        
        # 执行测试
        result = self.manager.write_config(config_content)
        
        # 验证结果
        self.assertTrue(result)
        mock_exists.assert_called_once_with(os.path.dirname(self.manager.config_path))
        mock_makedirs.assert_called_once_with(os.path.dirname(self.manager.config_path), exist_ok=True)
        mock_file.assert_called_once_with(self.manager.config_path, 'w')
        mock_file().write.assert_called_once_with(config_content)
    
    @patch('app.utils.keepalived_manager.subprocess.run')
    def test_validate_config_success(self, mock_run):
        """测试配置验证成功"""
        # 模拟验证成功
        mock_result = Mock()
        mock_result.returncode = 0
        mock_run.return_value = mock_result
        
        # 执行测试
        result = self.manager.validate_config()
        
        # 验证结果
        self.assertTrue(result)
        mock_run.assert_called_once_with(
            ["keepalived", "-t", "-f", self.manager.config_path],
            capture_output=True,
            text=True
        )
    
    @patch('app.utils.keepalived_manager.subprocess.run')
    def test_validate_config_failure(self, mock_run):
        """测试配置验证失败"""
        # 模拟验证失败
        mock_result = Mock()
        mock_result.returncode = 1
        mock_result.stderr = "Configuration error"
        mock_run.return_value = mock_result
        
        # 执行测试
        result = self.manager.validate_config()
        
        # 验证结果
        self.assertFalse(result)
    
    @patch('app.utils.keepalived_manager.subprocess.run')
    def test_reload_service_success(self, mock_run):
        """测试成功重载服务"""
        # 模拟重载成功
        mock_result = Mock()
        mock_result.returncode = 0
        mock_run.return_value = mock_result
        
        # 执行测试
        result = self.manager.reload_service()
        
        # 验证结果
        self.assertTrue(result)
        mock_run.assert_called_once_with(
            ["systemctl", "reload", self.manager.service_name],
            capture_output=True,
            text=True
        )
    
    @patch('app.utils.keepalived_manager.subprocess.run')
    def test_restart_service_success(self, mock_run):
        """测试成功重启服务"""
        # 模拟重启成功
        mock_result = Mock()
        mock_result.returncode = 0
        mock_run.return_value = mock_result
        
        # 执行测试
        result = self.manager.restart_service()
        
        # 验证结果
        self.assertTrue(result)
        mock_run.assert_called_once_with(
            ["systemctl", "restart", self.manager.service_name],
            capture_output=True,
            text=True
        )
    
    @patch('app.utils.keepalived_manager.subprocess.run')
    def test_is_running_true(self, mock_run):
        """测试服务正在运行"""
        # 模拟服务正在运行
        mock_result = Mock()
        mock_result.returncode = 0
        mock_run.return_value = mock_result
        
        # 执行测试
        result = self.manager.is_running()
        
        # 验证结果
        self.assertTrue(result)
        mock_run.assert_called_once_with(
            ["systemctl", "is-active", "--quiet", self.manager.service_name],
            capture_output=True
        )
    
    @patch('app.utils.keepalived_manager.os.path.exists')
    @patch('app.utils.keepalived_manager.KeepAlivedConfigManager')
    def test_get_vrrp_status_success(self, mock_config_manager_class, mock_exists):
        """测试成功获取VRRP状态"""
        # 模拟配置文件存在
        mock_exists.return_value = True
        
        # 模拟配置管理器
        mock_config_manager = Mock()
        mock_config_manager_class.return_value = mock_config_manager
        
        # 模拟加载配置成功
        mock_load_result = Mock()
        mock_load_result.__bool__ = Mock(return_value=True)
        mock_config_manager.load_config.return_value = mock_load_result
        
        # 模拟VRRP实例
        mock_config_manager.vrrp_instances = ["VI_1"]
        mock_vrrp_instance = Mock()
        mock_config_manager.vrrp.get_vrrp_instance.return_value = mock_vrrp_instance
        
        # 模拟状态参数
        mock_state_param = Mock()
        mock_state_param.value = "MASTER"
        mock_vrrp_instance.get_param.return_value = mock_state_param
        
        # 执行测试
        result = self.manager.get_vrrp_status()
        
        # 验证结果
        self.assertIsInstance(result, dict)
        self.assertEqual(result["VI_1"], "MASTER")
    
    @patch('app.utils.keepalived_manager.PYROUTE2_AVAILABLE', True)
    @patch.dict('sys.modules', {
        'pyroute2': Mock(),
        'pyroute2.IPVS': Mock(),
        'pyroute2.IPVSService': Mock(),
        'pyroute2.IPVSDest': Mock()
    })
    def test_get_real_server_status_success(self):
        """测试成功获取真实服务器状态"""
        # 从sys.modules中获取模拟的模块
        import pyroute2
        mock_ipvs_class = pyroute2.IPVS
        mock_ipvs_service = pyroute2.IPVSService
        mock_ipvs_dest = pyroute2.IPVSDest
        
        # 模拟IPVS实例和返回数据
        mock_ipvs_instance = Mock()
        mock_service_msg = Mock()
        mock_dest_msg = Mock()
        
        mock_service = Mock()
        mock_service.get.side_effect = lambda x: {"addr": "192.168.1.100", "port": 80}[x]
        
        mock_dest = Mock()
        mock_dest.get.side_effect = lambda x, default=None: {
            'addr': '10.0.0.1',
            'port': 8080,
            'weight': 1
        }.get(x, default)
        
        mock_ipvs_class.return_value = mock_ipvs_instance
        mock_ipvs_service.from_message.return_value = mock_service
        mock_ipvs_dest.from_message.return_value = mock_dest
        mock_ipvs_instance.service.return_value = [mock_service_msg]
        mock_ipvs_instance.dest.return_value = [mock_dest_msg]
        
        result = self.manager.get_real_server_status()
        
        # 验证结果
        self.assertIsInstance(result, list)
    
    @patch('app.utils.keepalived_manager.os.path.exists')
    @patch('app.utils.keepalived_manager.KeepAlivedConfigManager')
    def test_parse_config_vrrp_instances_success(self, mock_config_manager_class, mock_exists):
        """测试成功解析VRRP实例"""
        # 模拟配置文件存在
        mock_exists.return_value = True
        
        # 模拟配置管理器
        mock_config_manager = Mock()
        mock_config_manager_class.return_value = mock_config_manager
        
        # 模拟加载配置成功
        mock_load_result = Mock()
        mock_load_result.__bool__ = Mock(return_value=True)
        mock_config_manager.load_config.return_value = mock_load_result
        
        # 模拟VRRP实例
        mock_config_manager.vrrp_instances = ["VI_1", "VI_2"]
        
        # 执行测试
        result = self.manager.parse_config_vrrp_instances()
        
        # 验证结果
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 2)
    
    @patch('app.utils.keepalived_manager.os.path.exists')
    @patch('app.utils.keepalived_manager.KeepAlivedConfigManager')
    def test_parse_config_real_servers_success(self, mock_config_manager_class, mock_exists):
        """测试成功解析真实服务器"""
        # 模拟配置文件存在
        mock_exists.return_value = True
        
        # 模拟配置管理器
        mock_config_manager = Mock()
        mock_config_manager_class.return_value = mock_config_manager
        
        # 模拟加载配置成功
        mock_load_result = Mock()
        mock_load_result.__bool__ = Mock(return_value=True)
        mock_config_manager.load_config.return_value = mock_load_result
        
        # 模拟虚拟服务器
        mock_config_manager.virtual_servers = ["virtual_server_192_168_1_100_80"]
        mock_virtual_server = Mock()
        mock_config_manager.virtual_server.get_virtual_server.return_value = mock_virtual_server
        
        # 执行测试
        result = self.manager.parse_config_real_servers()
        
        # 验证结果
        self.assertIsInstance(result, list)

if __name__ == '__main__':
    unittest.main()