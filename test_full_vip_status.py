 #!/usr/bin/env python3

import sys
import os
import json
import time
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

from app.utils.keepalived_manager import KeepalivedManager
from app.services.config_watcher import ConfigWatcher

def test_full_vip_status():
    """测试完整的VIP状态检查和上报流程"""
    print("=== 测试完整的VIP状态检查和上报流程 ===")
    
    # 创建keepalived管理器
    manager = KeepalivedManager()
    
    # 创建配置观察器
    watcher = ConfigWatcher()
    
    # 1. 检查本地IP地址
    print("1. 检查本地IP地址:")
    local_ips = manager.get_all_local_ips()
    print(f"   本地IP地址: {local_ips}")
    
    # 2. 检查配置中的VIP地址
    print("2. 检查配置中的VIP地址:")
    config_vips = manager.parse_config_virtual_ips()
    print(f"   配置中的VIP地址: {config_vips}")
    
    # 3. 检查VIP是否存在
    print("3. 检查VIP是否存在:")
    has_vip = manager.check_vip_presence()
    print(f"   VIP是否存在: {has_vip}")
    
    # 4. 检查keepalived服务状态
    print("4. 检查keepalived服务状态:")
    is_running = manager.is_running()
    print(f"   keepalived是否运行: {is_running}")
    
    # 5. 生成状态信息
    print("5. 生成状态信息:")
    status_info = {
        "timestamp": time.time(),
        "node_name": "192.168.16.2",
        "cluster_name": "test",
        "keepalived_running": is_running,
        "has_vip": has_vip,
        "vrrp_status": manager.get_vrrp_status(),
        "real_server_status": manager.get_real_server_status(),
        "config_vrrp_instances": manager.parse_config_vrrp_instances(),
        "config_real_servers": manager.parse_config_real_servers()
    }
    
    print(f"   状态信息: {json.dumps(status_info, indent=2, ensure_ascii=False)}")
    
    # 6. 模拟上报状态
    print("6. 模拟上报状态:")
    print(f"   模拟上报到etcd: has_vip={has_vip}, keepalived_running={is_running}")

if __name__ == "__main__":
    test_full_vip_status()