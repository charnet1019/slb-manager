#!/usr/bin/env python3
"""
测试脚本用于模拟config_watcher中的get_real_server_status调用
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

def test_config_watcher_status():
    """测试config_watcher中的状态获取"""
    try:
        from app.utils.keepalived_manager import KeepalivedManager
        print("成功导入KeepalivedManager")
        
        # 创建KeepalivedManager实例
        manager = KeepalivedManager()
        print("成功创建KeepalivedManager实例")
        
        # 检查keepalived是否运行
        is_running = manager.is_running()
        print(f"Keepalived运行状态: {is_running}")
        
        # 获取真实服务器状态
        print("正在获取真实服务器状态...")
        real_server_status = manager.get_real_server_status()
        
        print(f"获取到 {len(real_server_status)} 个真实服务器状态记录")
        for i, rs_status in enumerate(real_server_status):
            print(f"  真实服务器 {i+1}:")
            for key, value in rs_status.items():
                print(f"    {key}: {value}")
        
        if not real_server_status:
            print("没有获取到真实服务器状态信息")
            
        # 同时获取配置中的真实服务器信息
        print("\n正在获取配置中的真实服务器信息...")
        config_real_servers = manager.parse_config_real_servers()
        print(f"配置中有 {len(config_real_servers)} 个真实服务器:")
        for i, server in enumerate(config_real_servers):
            print(f"  配置服务器 {i+1}: {server}")
            
        return real_server_status, config_real_servers
            
    except ImportError as e:
        print(f"导入模块失败: {e}")
    except Exception as e:
        print(f"发生错误: {e}")
        import traceback
        traceback.print_exc()
        
    return [], []

if __name__ == "__main__":
    test_config_watcher_status()