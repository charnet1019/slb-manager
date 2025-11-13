#!/usr/bin/env python3

import sys
import os
import json
import time
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

from app.utils.keepalived_manager import KeepalivedManager

def test_vip_presence():
    """测试VIP存在性检查"""
    manager = KeepalivedManager()
    
    # 检查VIP是否存在
    has_vip = manager.check_vip_presence()
    
    print(f"VIP存在性检查结果: {has_vip}")
    
    # 获取详细信息用于调试
    local_ips = manager.get_all_local_ips()
    vips = manager.parse_config_virtual_ips()
    
    print(f"本机IP地址: {local_ips}")
    print(f"配置中的VIP地址: {vips}")
    
    # 生成状态信息（模拟agent上报的内容）
    status_info = {
        "timestamp": time.time(),
        "node_name": "192.168.16.2",
        "cluster_name": "test",
        "keepalived_running": manager.is_running(),
        "has_vip": has_vip,
        "vrrp_status": manager.get_vrrp_status(),
        "real_server_status": manager.get_real_server_status(),
        "config_vrrp_instances": manager.parse_config_vrrp_instances(),
        "config_real_servers": manager.parse_config_real_servers()
    }
    
    print(f"生成的状态信息: {json.dumps(status_info, indent=2, ensure_ascii=False)}")

if __name__ == "__main__":
    test_vip_presence()