#!/usr/bin/env python3
import json

# 模拟从后端获取的节点状态数据
node_status_samples = [
    # 情况1: 有config_real_servers字段
    {
        "timestamp": 1762311462.1681354,
        "node_name": "192.168.16.2",
        "cluster_name": "test",
        "keepalived_running": True,
        "has_vip": True,
        "vrrp_status": {
            "VI_192_168_16_10": "MASTER"
        },
        "real_server_status": [
            {
                "vip": "192.168.16.10",
                "vip_port": 80,
                "ip": "192.168.16.2",
                "port": 80,
                "weight": "1",
                "state": "UP"
            }
        ],
        "config_vrrp_instances": [
            "VI_192_168_16_10"
        ],
        "config_real_servers": [
            {
                "vip": "192.168.16.10",
                "vip_port": "80",
                "ip": "192.168.16.2",
                "port": "80"
            }
        ]
    },
    # 情况2: 没有config_real_servers字段，但有virtual_ipaddress字段
    {
        "timestamp": 1762311462.1681354,
        "node_name": "192.168.16.3",
        "cluster_name": "test",
        "keepalived_running": True,
        "has_vip": True,
        "vrrp_status": {
            "VI_192_168_16_10": "MASTER"
        },
        "real_server_status": [],
        "config_vrrp_instances": [
            "VI_192_168_16_10"
        ],
        "config_virtual_ips": [
            "192.168.16.10/24"
        ]
    },
    # 情况3: 既没有config_real_servers也没有config_virtual_ips
    {
        "timestamp": 1762311462.1681354,
        "node_name": "192.168.16.4",
        "cluster_name": "test",
        "keepalived_running": False,
        "has_vip": False,
        "vrrp_status": {},
        "real_server_status": [],
        "config_vrrp_instances": [],
        "config_real_servers": []
    }
]

def extract_vip_address(status_data):
    """从节点状态数据中提取VIP地址"""
    try:
        # 方法1: 从config_real_servers中提取
        if status_data and "config_real_servers" in status_data and len(status_data["config_real_servers"]) > 0:
            config_rs = status_data["config_real_servers"][0]
            if "vip" in config_rs:
                return config_rs["vip"]
        
        # 方法2: 从config_virtual_ips中提取
        if status_data and "config_virtual_ips" in status_data and len(status_data["config_virtual_ips"]) > 0:
            # 可能是CIDR格式，需要去除子网掩码
            vip_with_cidr = status_data["config_virtual_ips"][0]
            if "/" in vip_with_cidr:
                return vip_with_cidr.split("/")[0]
            else:
                return vip_with_cidr
                
    except Exception as e:
        print(f"提取VIP地址时出错: {e}")
    return ""

# 测试所有样本
for i, status_data in enumerate(node_status_samples):
    vip_address = extract_vip_address(status_data)
    print(f"样本 {i+1} 提取的VIP地址: '{vip_address}'")
    print(f"  has_vip: {status_data.get('has_vip', False)}")
    print(f"  vrrp_status: {status_data.get('vrrp_status', {})}")
    print()