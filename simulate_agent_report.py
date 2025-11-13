#!/usr/bin/env python3

import sys
import os
import json
import time
import etcd3
sys.path.insert(0, '/home/tim/workspace/slb-manager/slb-agent')

from app.utils.keepalived_manager import KeepalivedManager

def simulate_agent_report():
    """模拟agent状态上报过程"""
    # 创建etcd客户端
    etcd_client = etcd3.client(host='192.168.0.10', port=2379)
    
    # 创建keepalived管理器
    manager = KeepalivedManager()
    
    # 检查VIP是否存在
    has_vip = manager.check_vip_presence()
    
    # 生成状态信息
    status_info = {
        "timestamp": time.time(),
        "node_name": "192.168.16.2",
        "cluster_name": "test",
        "keepalived_running": manager.is_running(),
        "has_vip": has_vip,  # 这是我们要检查的关键字段
        "vrrp_status": manager.get_vrrp_status(),
        "real_server_status": manager.get_real_server_status(),
        "config_vrrp_instances": manager.parse_config_vrrp_instances(),
        "config_real_servers": manager.parse_config_real_servers()
    }
    
    print(f"生成的状态信息: {json.dumps(status_info, indent=2, ensure_ascii=False)}")
    
    # 上报到etcd
    status_key = "/keepalived/clusters/test/nodes/192.168.16.2/status"
    etcd_client.put(status_key, json.dumps(status_info))
    
    print(f"状态已上报到etcd: {status_key}")
    
    # 验证上报结果
    status_data = etcd_client.get(status_key)[0]
    if status_data:
        status_dict = json.loads(status_data.decode('utf-8'))
        print(f"etcd中存储的状态信息: {json.dumps(status_dict, indent=2, ensure_ascii=False)}")
        print(f"has_vip字段值: {status_dict.get('has_vip')}")

if __name__ == "__main__":
    simulate_agent_report()