#!/usr/bin/env python3

import sys
import os
import json
import time
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

from app.utils.keepalived_manager import KeepalivedManager

def test_rs_status_display():
    """测试RS状态显示功能"""
    manager = KeepalivedManager()
    
    print("=== 测试RS状态显示功能 ===")
    
    # 1. 获取真实服务器状态
    print("1. 获取真实服务器状态:")
    rs_status = manager.get_real_server_status()
    print(f"   RS状态: {json.dumps(rs_status, indent=2, ensure_ascii=False)}")
    
    # 如果RS状态为空，模拟一些数据用于测试
    if not rs_status:
        print("   RS状态为空，模拟一些测试数据:")
        rs_status = [
            {
                "vip": "192.168.16.10",
                "vip_port": 80,
                "ip": "192.168.16.2",
                "port": 80,
                "weight": "1",
                "state": "UP"
            },
            {
                "vip": "192.168.16.10",
                "vip_port": 80,
                "ip": "192.168.16.3",
                "port": 80,
                "weight": "1",
                "state": "DOWN"
            }
        ]
        print(f"   模拟的RS状态: {json.dumps(rs_status, indent=2, ensure_ascii=False)}")
    
    # 2. 解析配置中的真实服务器
    print("2. 解析配置中的真实服务器:")
    config_rs = manager.parse_config_real_servers()
    print(f"   配置中的RS: {config_rs}")
    
    # 3. 检查keepalived服务状态
    print("3. 检查keepalived服务状态:")
    is_running = manager.is_running()
    print(f"   keepalived是否运行: {is_running}")
    
    # 4. 生成模拟的节点状态信息
    print("4. 生成模拟的节点状态信息:")
    status_info = {
        "timestamp": time.time(),
        "node_name": "192.168.16.2",
        "cluster_name": "test",
        "keepalived_running": is_running,
        "has_vip": manager.check_vip_presence(),
        "vrrp_status": manager.get_vrrp_status(),
        "real_server_status": rs_status,
        "config_vrrp_instances": manager.parse_config_vrrp_instances(),
        "config_real_servers": config_rs
    }
    
    print(f"   节点状态信息: {json.dumps(status_info, indent=2, ensure_ascii=False)}")

if __name__ == "__main__":
    test_rs_status_display()