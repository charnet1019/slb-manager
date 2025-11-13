import pytest
from unittest.mock import patch, Mock
import sys
from app.main import main, signal_handler

class TestMain:
    """测试主程序"""
    
    @patch('app.main.ConfigWatcher')
    @patch('app.main.signal.signal')
    def test_main_success(self, mock_signal, mock_config_watcher):
        """测试主程序成功运行"""
        # 设置mock
        mock_watcher_instance = Mock()
        mock_config_watcher.return_value = mock_watcher_instance
        mock_watcher_instance.connect_etcd.return_value = True
        mock_watcher_instance.watch_config_changes.side_effect = KeyboardInterrupt()  # 模拟中断
        
        # 执行测试
        with pytest.raises(SystemExit):
            main()
        
        # 验证调用
        mock_config_watcher.assert_called_once()
        mock_watcher_instance.connect_etcd.assert_called_once()
        mock_watcher_instance.watch_config_changes.assert_called_once()
        assert mock_signal.call_count == 2  # SIGINT and SIGTERM
    
    @patch('app.main.ConfigWatcher')
    def test_main_etcd_connection_error(self, mock_config_watcher):
        """测试主程序etcd连接错误"""
        # 设置mock
        mock_watcher_instance = Mock()
        mock_config_watcher.return_value = mock_watcher_instance
        mock_watcher_instance.connect_etcd.side_effect = Exception("Connection failed")
        
        # 执行测试
        with pytest.raises(SystemExit):
            main()
    
    def test_signal_handler(self, capsys):
        """测试信号处理器"""
        with pytest.raises(SystemExit):
            signal_handler(None, None)
        
        captured = capsys.readouterr()
        assert "Received signal, shutting down" in captured.out